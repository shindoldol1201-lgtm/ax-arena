// Extract each mech's shape list from ../../index.html into shapes.json (needs `npm i three@0.147`).
const THREE=require('three');global.THREE=THREE;const fs=require('fs'),path=require('path');
const html=fs.readFileSync(path.join(__dirname,'../../index.html'),'utf8');
let src=html.slice(html.indexOf('/* ---------- palette ---------- */'),html.indexOf('let cur=0,CMAP=null;'));
src+=`\nlet CMAP=null;module.exports={ANIMALS,mechBody,get shapes(){return shapes},reset(){shapes=[];stack=[new THREE.Matrix4()];layer='mech';CMAP={[W]:17,[W2]:18,[FR]:19,[BK]:20,[DK]:20,[GLW]:21}},PAL,GLOW:[...GLOW]}`;
const m={exports:{}};new Function('module','THREE',src)(m,THREE);const R=m.exports,out=[];
for(const a of R.ANIMALS){R.reset();R.mechBody(a);
 const sh=R.shapes.map(s=>{const w=s.inv.clone().invert(),o={t:s.t,m:w.elements.map(v=>+v.toFixed(5)),c:s.c};
  if(s.t===0||s.t===4)Object.assign(o,{p:[s.x,s.y,s.z],h:s.h,k:s.k});if(s.t===1)Object.assign(o,{p:[s.x,s.y,s.z],r:s.r});
  if(s.t===2)Object.assign(o,{a:s.a,d:s.d,r:s.r});if(s.t===3)Object.assign(o,{p:[s.x,s.y,s.z],r:s.r,hh:s.hh});
  const c=s.t===2?new THREE.Vector3(s.a[0]+s.d[0]/2,s.a[1]+s.d[1]/2,s.a[2]+s.d[2]/2):new THREE.Vector3(s.x,s.y,s.z);c.applyMatrix4(w);o.ctr=[c.x,c.y,c.z];return o});
 const cols={};for(const s of sh)cols[s.c]=s.c>=17?a.c[s.c-17]:R.PAL[s.c];
 out.push({id:a.id,wp:a.wp||'rifle',sh:a.sh||1,shapes:sh,cols,glow:R.GLOW})}
fs.writeFileSync(path.join(__dirname,'shapes.json'),JSON.stringify(out));console.log(out.length,'mechs');
