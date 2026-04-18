const fs = require('fs');
const path = require('path');
const readline = require('readline');

const dir = 'c:\\Users\\Seth\\just-monika\\just-monika\\convos\\extracted';

async function processFile(filePath) {
    const fileStream = fs.createReadStream(filePath);
    const rl = readline.createInterface({ input: fileStream, crlfDelay: Infinity });

    let userMsgs = [];
    for await (const line of rl) {
        if (!line.includes('"user"') && !line.includes('"human"')) continue;
        try {
            const row = JSON.parse(line);
            
            // Check varying schemas
            let text = '';
            let isUser = false;

            if (row.message && (row.message.sender === 'human' || row.message.role === 'user')) {
                isUser = true;
                text = row.message.text || row.message.content || JSON.stringify(row.message.content);
            } else if (row.role === 'user' || row.sender === 'human') {
                isUser = true;
                text = row.text || row.content || JSON.stringify(row.content);
            }
            
            if (isUser && text != null) {
                if (Array.isArray(text)) {
                    text = text.map(c => c.text || c.type || '').join(' ');
                } else if (typeof text !== 'string') {
                    text = JSON.stringify(text);
                }
                userMsgs.push(text.substring(0, 1000));
            }
        } catch (e) {}
    }

    if (userMsgs.length > 0) {
        console.log(`\n=== LAST 2 USER MESSAGES FROM ${path.basename(path.dirname(filePath))} ===`);
        const last2 = userMsgs.slice(-2);
        for (const msg of last2) {
            console.log(`USER: ${msg}`);
        }
    }
}

async function main() {
    const folders = fs.readdirSync(dir).filter(f => fs.statSync(path.join(dir, f)).isDirectory());
    for (const folder of folders) {
        const folderPath = path.join(dir, folder);
        const files = fs.readdirSync(folderPath).filter(f => f.endsWith('.jsonl') && !f.includes('metadata'));
        for (const file of files) {
            await processFile(path.join(folderPath, file));
        }
    }
}

main();
