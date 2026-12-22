// Regenerate the server's allowlisted prompts when the question bank changes.
const fs=require('node:fs')
const bank=require('node:vm').runInNewContext(fs.readFileSync('questions-bank.js','utf8')+'\nQUESTION_BANK')
fs.writeFileSync('study-bank.json', JSON.stringify(bank.map(({question,answer,explanation})=>({question,answer,explanation})),null,2)+'\n')
