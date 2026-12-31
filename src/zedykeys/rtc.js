(function(){
"use strict";
const peers=new Map(), prefix="ZK19:";
const emit=(...args)=>console.log(prefix+JSON.stringify(args));
const random=()=>Array.from(crypto.getRandomValues(new Uint8Array(16)),b=>b.toString(16).padStart(2,"0")).join("");
let ws,host,room,token;
const live=()=>[...peers.values()].some(p=>p.dc&&p.dc.readyState==="open");
function lost(s,reason,retry=true,detail=""){
 if(ws!==s)return;
 ws=null;
 s.onclose=null;
 s.close();
 if(host)emit("lost",reason,retry,detail);
 else if(!live()&&![...peers.values()].some(p=>p.pc.remoteDescription))emit("fail",reason,retry,detail);
}
window.zkHeartbeat=()=>{
 if(ws&&ws.readyState===1)ws.send(JSON.stringify({type:"HEARTBEAT"}));
};
window.zkTimeout=()=>{if(ws)lost(ws,"OPEN_TIMEOUT");};
function close(id){
 const p=peers.get(id);
 if(!p)return;
 peers.delete(id);
 clearTimeout(p.expire);
 if(p.dc)p.dc.close();
 p.pc.close();
 emit("closed",id);
}
function signal(type,p,data){
 if(!ws||ws.readyState!==1)throw Error();
 ws.send(JSON.stringify({type,dst:p.remote,payload:{type:"data",connectionId:p.id,...data}}));
}
function attach(p,dc){
 if(p.dc||dc.label!=="zk19"||!dc.ordered){dc.close();return;}
 p.dc=dc;
 dc.binaryType="arraybuffer";
 dc.onopen=()=>{clearTimeout(p.expire);emit("stage","ICE_CONNECTED");emit("peer",p.id);};
 dc.onmessage=e=>{
  if(!(e.data instanceof ArrayBuffer)||e.data.byteLength>8192||++p.count>4000){close(p.id);return;}
  emit("bytes",p.id,btoa(String.fromCharCode(...new Uint8Array(e.data))));
 };
 dc.onclose=dc.onerror=()=>close(p.id);
}
async function create(remote,id,offer){
 const pc=new RTCPeerConnection({iceServers:[{urls:"stun:stun.l.google.com:19302"},{urls:"stun:stun.cloudflare.com:3478"}]});
 const p={socket:ws,pc,remote,id,count:0,waiting:[],local:[],sent:false};
 peers.set(id,p);
 p.expire=setTimeout(()=>{
  if(!host)emit("fail",pc.remoteDescription?"ICE_TIMEOUT":"NO_ANSWER");
  close(id);
 },20000);
 pc.oniceconnectionstatechange=()=>{
  if(pc.iceConnectionState==="failed"&&peers.has(id)){
   if(!host)emit("fail","ICE_FAILED");
   close(id);
  }
 };
 pc.onicecandidate=e=>{
  if(!e.candidate||peers.get(id)!==p||p.socket!==ws)return;
  if(!p.sent)p.local.push(e.candidate);
  else if(ws&&ws.readyState===1)signal("CANDIDATE",p,{candidate:e.candidate});
 };
 if(offer){
  pc.ondatachannel=e=>attach(p,e.channel);
  await pc.setRemoteDescription(offer);
  await pc.setLocalDescription(await pc.createAnswer());
 }else{
  attach(p,pc.createDataChannel("zk19",{ordered:true}));
  await pc.setLocalDescription(await pc.createOffer());
 }
 if(peers.get(id)!==p||p.socket!==ws)return;
 signal(offer?"ANSWER":"OFFER",p,{sdp:pc.localDescription,label:"zk19",reliable:true,serialization:"raw"});
 emit("stage",offer?"ANSWER_SENT":"OFFER_SENT");
 p.sent=true;
 for(const candidate of p.local)signal("CANDIDATE",p,{candidate});
 p.local=[];
}
async function handle(s,m){
 if(s!==ws)return;
 const {type,src,payload}=m;
 if(type==="OPEN"){
  s.accepted=true;
  emit("ready");
  if(!host)await create(room,"dc_"+random(),null);
  return;
 }
 if(type==="ID-TAKEN"){ws=null;s.onclose=null;s.close();emit("collision");return;}
 if(type==="INVALID-KEY"||type==="ERROR"){lost(s,type,false);return;}
 if(!host&&type==="EXPIRE"&&!live()){emit("fail","NO_HOST");return;}
 if(!payload||payload.type!=="data"||typeof src!=="string")return;
 const id=payload.connectionId;
 if(typeof id!=="string"||!/^dc_[a-f0-9]{32}$/.test(id))return;
 const p=peers.get(id);
 if(host&&type==="OFFER"&&/^zk19g[a-f0-9]{32}$/.test(src)&&!p&&peers.size<6&&payload.sdp&&payload.sdp.type==="offer"){
  emit("stage","OFFER_RECEIVED");
  try{await create(src,id,payload.sdp);}catch(e){close(id);}
 }else if(p&&p.remote===src){
  if(type==="ANSWER"&&!host&&!p.pc.remoteDescription){
   emit("stage","ANSWER_RECEIVED");
   await p.pc.setRemoteDescription(payload.sdp);
   for(const c of p.waiting)await p.pc.addIceCandidate(c).catch(()=>{});
   p.waiting=[];
  }else if(type==="CANDIDATE"&&payload.candidate){
   if(p.pc.remoteDescription)await p.pc.addIceCandidate(payload.candidate).catch(()=>{});
   else if(p.waiting.length<64)p.waiting.push(payload.candidate);
  }
 }
}
window.zkStart=(hosting,destination)=>{
 if(room!==destination||!token)token=random();
 host=hosting;room=destination;
 if(ws){ws.onclose=null;ws.close();}
 const id=host?room:"zk19g"+random();
 const s=ws=new WebSocket("wss://0.peerjs.com/peerjs?key=peerjs&id="+id+"&token="+token+"&version=1.5.5");
 let pending=Promise.resolve();
 s.onclose=e=>lost(s,"WS_"+e.code,![1008,4001,4003].includes(e.code),e.reason||"");
 s.onmessage=e=>{
  if(typeof e.data!=="string"||e.data.length>65536)return;
  pending=pending.then(()=>handle(s,JSON.parse(e.data))).catch(()=>{if(s===ws&&!host&&!live())emit("fail","SDP_ERROR");});
 };
};
setInterval(()=>{for(const p of peers.values())p.count=0;},2000);
window.zkSend=(id,b)=>{
 const p=peers.get(id);
 if(!p||!p.dc||p.dc.readyState!=="open"||p.dc.bufferedAmount>32768){close(id);return;}
 try{p.dc.send(Uint8Array.from(atob(b),c=>c.charCodeAt(0)));}catch(e){close(id);}
};
window.zkClose=close;
})();
