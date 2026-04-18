const fs = require('fs');
const file = 'c:\\Users\\Seth\\just-monika\\just-monika\\convos\\extracted\\transcript-1774406594715\\ff5b6123-6b1a-4677-bc51-be28bd6bbe88.jsonl';
const lines = fs.readFileSync(file, 'utf8').split('\n');
let count = 0;
let outText = '';
for (const line of lines) {
    if (!line) continue;
    try {
        const obj = JSON.parse(line);
        if (obj.message && obj.message.role === 'user') {
            const content = obj.message.content;
            if (Array.isArray(content)) {
                const textNodes = content.filter(c => c.type === 'text');
                for (const t of textNodes) {
                    outText += `\n--- USER PROMPT ${++count} ---\n${t.text}\n`;
                }
            } else if (typeof content === 'string') {
                outText += `\n--- USER PROMPT ${++count} ---\n${content}\n`;
            }
        }
    } catch(e) {}
}
fs.writeFileSync('c:\\Users\\Seth\\just-monika\\just-monika\\convos\\extracted\\log.utf8.txt', outText, 'utf8');
