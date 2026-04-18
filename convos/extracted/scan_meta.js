const fs = require('fs');
const path = require('path');

const dir = 'c:\\Users\\Seth\\just-monika\\just-monika\\convos\\extracted';

const folders = fs.readdirSync(dir).filter(f => fs.statSync(path.join(dir, f)).isDirectory());
for (const folder of folders) {
    const metaPath = path.join(dir, folder, 'metadata.json');
    if (fs.existsSync(metaPath)) {
        try {
            const meta = JSON.parse(fs.readFileSync(metaPath, 'utf8'));
            console.log(`\n=== TITLE: ${meta.title} ===`);
            console.log(`SUMMARY: ${meta.summary || meta.description || 'No summary'}`);
            console.log(`PATH: ${folder}`);
        } catch(e) { console.error('Error reading ' + metaPath); }
    }
}
