#!/bin/sh
# Build report/report.pdf from report/report.md (needs pandoc and node + playwright).
cd "$(dirname "$0")"
pandoc report.md -s --css style.css --embed-resources --resource-path=.:.. -o report.html
node -e "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file://'+process.cwd()+'/report.html');await p.pdf({path:'report.pdf',format:'Letter',margin:{top:'0.6in',bottom:'0.6in',left:'0.6in',right:'0.6in'}});await b.close()})()"
