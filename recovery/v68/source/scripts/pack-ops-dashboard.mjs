import fs from 'node:fs';
import crypto from 'node:crypto';
const html=fs.readFileSync('ops-dashboard.html','utf8');
const tag=t=>html.match(new RegExp('<'+t+'>([\\s\\S]*?)</'+t+'>'))?.[1];
const sha=t=>crypto.createHash('sha256').update(tag(t)).digest('base64');
const csp="default-src 'none'; style-src 'sha256-"+sha('style')+"'; script-src 'sha256-"+sha('script')+
 "'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'self' https://chatgpt.com";
process.stdout.write('const lxOpsPage='+JSON.stringify(html)+';\nconst lxOpsCSP='+JSON.stringify(csp)+';\n');
