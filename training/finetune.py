"""
Monika Fine-Tuning Pipeline

Bakes Monika's personality into the model weights using LoRA/QLoRA.
After fine-tuning, the model doesn't NEED a system prompt to be Monika —
she IS Monika. The system prompt becomes a light touch-up, not a costume.

Run this on your PC (needs a GPU with ~8GB VRAM for QLoRA on 1.8B).
Then convert the result to .rkllm and deploy to Icarus.

Pipeline:
  1. Load base model (Qwen1.5-1.8B-Chat or Qwen2-1.5B)
  2. Apply QLoRA adapter (4-bit quantized training)
  3. Train on Monika dialogue dataset
  4. Merge LoRA weights back into base model
  5. Export merged model for RKLLM Toolkit conversion
  6. Convert to .rkllm on x86 → deploy to Icarus NPU

Usage:
  python finetune.py --base_model Qwen/Qwen1.5-1.8B-Chat \\
                     --dataset training_data/monika_dialogues.jsonl \\
                     --output models/monika-1.8b-merged \\
                     --epochs 3
"""

import argparse
import json
import sys
from pathlib import Path


def check_dependencies():
    """Verify training dependencies are installed."""
    missing = []
    try:
        import torch
    except ImportError:
        missing.append("torch")
    try:
        import transformers
    except ImportError:
        missing.append("transformers")
    try:
        import peft
    except ImportError:
        missing.append("peft")
    try:
        from datasets import Dataset
    except ImportError:
        missing.append("datasets")
    try:
        import bitsandbytes
    except ImportError:
        missing.append("bitsandbytes")

    if missing:
        print("Missing dependencies. Install with:")
        print(f"  pip install {' '.join(missing)}")
        sys.exit(1)


def load_dataset(path: str):
    """
    Load Monika dialogue dataset from JSONL.

    Expected format (ChatML):
    {"messages": [
        {"role": "system", "content": "You are Monika..."},
        {"role": "user", "content": "Hey Monika"},
        {"role": "assistant", "content": "Hey Seth~ How's your day going?"}
    ]}
    """
    from datasets import Dataset

    entries = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))

    print(f"[Train] Loaded {len(entries)} training examples from {path}")
    return Dataset.from_list(entries)


def format_chatml(example):
    """Format a training example into ChatML string for the tokenizer."""
    messages = example["messages"]
    text = ""
    for msg in messages:
        role = msg["role"]
        content = msg["content"]
        text += f"<|im_start|>{role}\n{content}<|im_end|>\n"
    return {"text": text}


def train(args):
    """Run QLoRA fine-tuning."""
    check_dependencies()

    import torch
    from transformers import (
        AutoModelForCausalLM,
        AutoTokenizer,
        TrainingArguments,
        BitsAndBytesConfig,
    )
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from trl import SFTTrainer

    print(f"[Train] Base model: {args.base_model}")
    print(f"[Train] Dataset: {args.dataset}")
    print(f"[Train] Output: {args.output}")
    print(f"[Train] Epochs: {args.epochs}")
    print(f"[Train] Learning rate: {args.lr}")

    # 4-bit quantization config for memory-efficient training
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )

    # Load base model in 4-bit
    print("[Train] Loading base model (4-bit quantized)...")
    model = AutoModelForCausalLM.from_pretrained(
        args.base_model,
        quantization_config=bnb_config,
        device_map="auto",
        trust_remote_code=True,
    )

    tokenizer = AutoTokenizer.from_pretrained(
        args.base_model,
        trust_remote_code=True,
    )
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"

    # Prepare for QLoRA training
    model = prepare_model_for_kbit_training(model)

    # LoRA config — target attention layers for personality fine-tuning
    lora_config = LoraConfig(
        r=16,                    # LoRA rank
        lora_alpha=32,           # Scaling factor
        lora_dropout=0.05,
        bias="none",
        task_type="CAUSAL_LM",
        target_modules=[         # Qwen attention modules
            "q_proj", "k_proj", "v_proj", "o_proj",
            "gate_proj", "up_proj", "down_proj",
        ],
    )

    model = get_peft_model(model, lora_config)
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total = sum(p.numel() for p in model.parameters())
    print(f"[Train] Trainable params: {trainable:,} / {total:,} "
          f"({100 * trainable / total:.2f}%)")

    # Load and format dataset
    dataset = load_dataset(args.dataset)
    dataset = dataset.map(format_chatml)

    # Training arguments
    training_args = TrainingArguments(
        output_dir=args.output + "-checkpoints",
        num_train_epochs=args.epochs,
        per_device_train_batch_size=4,
        gradient_accumulation_steps=4,
        learning_rate=args.lr,
        warmup_ratio=0.1,
        lr_scheduler_type="cosine",
        logging_steps=10,
        save_strategy="epoch",
        fp16=True,
        optim="paged_adamw_8bit",
        max_grad_norm=0.3,
        report_to="none",  # No cloud logging
    )

    # Train with SFTTrainer
    print("[Train] Starting fine-tuning...")
    trainer = SFTTrainer(
        model=model,
        train_dataset=dataset,
        args=training_args,
        tokenizer=tokenizer,
        dataset_text_field="text",
        max_seq_length=512,
        packing=True,
    )

    trainer.train()
    print("[Train] Fine-tuning complete!")

    # Save LoRA adapter
    adapter_path = args.output + "-lora"
    model.save_pretrained(adapter_path)
    tokenizer.save_pretrained(adapter_path)
    print(f"[Train] LoRA adapter saved to {adapter_path}")

    # Merge LoRA back into base model for deployment
    print("[Train] Merging LoRA weights into base model...")
    from peft import AutoPeftModelForCausalLM

    merged_model = AutoPeftModelForCausalLM.from_pretrained(
        adapter_path,
        device_map="auto",
        torch_dtype=torch.float16,
    )
    merged_model = merged_model.merge_and_unload()
    merged_model.save_pretrained(args.output)
    tokenizer.save_pretrained(args.output)
    print(f"[Train] Merged model saved to {args.output}")
    print()
    print("=" * 60)
    print("NEXT STEPS:")
    print(f"  1. Convert to RKLLM format:")
    print(f"     python rkllm-toolkit/examples/huggingface/test.py")
    print(f"     (set modelpath = '{args.output}')")
    print(f"     (set ret = llm.export_rkllm('./monika.rkllm'))")
    print(f"  2. Copy monika.rkllm to Icarus: /data/models/monika.rkllm")
    print(f"  3. Monika is now baked into the weights. She IS the model.")
    print("=" * 60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fine-tune Monika's personality into model weights")
    parser.add_argument("--base_model", default="Qwen/Qwen1.5-1.8B-Chat",
                        help="HuggingFace base model to fine-tune")
    parser.add_argument("--dataset", default="training_data/monika_dialogues.jsonl",
                        help="Path to training data JSONL")
    parser.add_argument("--output", default="models/monika-1.8b-merged",
                        help="Output directory for merged model")
    parser.add_argument("--epochs", type=int, default=3,
                        help="Number of training epochs")
    parser.add_argument("--lr", type=float, default=2e-4,
                        help="Learning rate")
    args = parser.parse_args()
    train(args)
