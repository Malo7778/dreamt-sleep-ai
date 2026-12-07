'use strict';
// Excel may export CSV with a BOM, a separator directive, or regional delimiters.
function decodeCSV(buffer) {
 const bytes = new Uint8Array(buffer);
 const encoding = bytes[0] === 255 && bytes[1] === 254 ? 'utf-16le' : bytes[0] === 254 && bytes[1] === 255 ? 'utf-16be' : 'utf-8';
 return new TextDecoder(encoding).decode(bytes).replace(/^\uFEFF/, '');
}
function csvRecords(text) {
 text = text.replace(/^\uFEFF/, '');
 let delimiter = ',';
 const directive = text.match(/^sep=([,;\t])\r?\n/i);
 if (directive) { delimiter = directive[1]; text = text.slice(directive[0].length); }
 else {
  const counts = {',':0, ';':0, '\t':0};
  let quoted = false;
  for (let i=0; i<text.length; i++) {
   const c=text[i];
   if (c==='"') { if (quoted && text[i+1]==='"') i++; else quoted=!quoted; }
   else if (!quoted) { if (c==='\r' || c==='\n') break; if (c in counts) counts[c]++; }
  }
  delimiter = Object.keys(counts).reduce((best,c)=>counts[c]>counts[best]?c:best, ',');
 }
 const records=[];
 let record=[],field='',quoted=false,closed=false;
 for (let i=0;i<text.length;i++) {
  const c=text[i];
  if (c==='"') {
   if (quoted && text[i+1]==='"') {field+='"';i++;}
   else if (quoted) {quoted=false;closed=true;}
   else if (!closed && field.trim()==='') {field='';quoted=true;}
   else throw Error('CSV 引号格式不正确');
  } else if (c===delimiter && !quoted) {record.push(field);field='';closed=false;}
  else if ((c==='\n'||c==='\r') && !quoted) {
   if(c==='\r'&&text[i+1]==='\n')i++;
   record.push(field);
   if(record.some(v=>v.trim()!==''))records.push(record);
   record=[];field='';closed=false;
  } else if (closed) { if (!/\s/.test(c)) throw Error('CSV 引号格式不正确'); }
  else field+=c;
 }
 if(quoted)throw Error('CSV 引号未闭合');
 record.push(field);
 if(record.some(v=>v.trim()!==''))records.push(record);
 return records;
}
