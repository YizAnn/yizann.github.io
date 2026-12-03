(()=>{
  const el=document.querySelector('.hero');if(!el)return;
  const mq=window.matchMedia("(prefers-reduced-motion: reduce)"),epoch=performance.now();let raf=0,px=0,py=0,last=0,visible=true;
  const reduced=()=>mq.matches;
  function canvas(c){if(!c)return null;const r=c.getBoundingClientRect(),w=r.width,h=r.height,d=Math.min(devicePixelRatio||1,1.8);if(!w||!h)return null;if(c.width!==Math.round(w*d)||c.height!==Math.round(h*d)){c.width=Math.round(w*d);c.height=Math.round(h*d)}const g=c.getContext("2d");if(!g)return null;g.setTransform(d,0,0,d,0,0);g.clearRect(0,0,w,h);return{g,w,h};}
  function draw(now){
   raf=0;if(document.hidden||!visible)return;
   const phase=reduced()?0:(now-epoch)/1000,t=reduced()?0:Math.min(1,Math.max(0,scrollY/Math.max(1,Math.min(innerHeight,document.documentElement.scrollHeight-innerHeight)))),ax=reduced()?0:px,ay=reduced()?0:py;
   el.style.setProperty("--p",String(t));el.style.setProperty("--x",String(ax));
   if(now-last>28||!last){
   last=now;
   const theta=.52+ax*.42+t*.6+.17*Math.sin(phase*.3),tilt=.26+ay*.2+.12*Math.sin(phase*.41),deform=.55*Math.sin(phase*.48),deform2=.48*Math.cos(phase*.37);
   function point(u,v){const rr=.62+.22*Math.cos(3*v+u*2.6+deform)+.11*Math.sin(v*5-u*2+deform2);return[rr*Math.cos(v)+u*.47,rr*Math.sin(v),.48*Math.sin(v*2+u*2.1+.45*Math.sin(phase*.35))+u*.38]}
   const a=canvas(document.querySelector('.artcanvas'));if(a){const{g,w,h}=a,mobile=w<701,S=Math.min(w*(mobile?.62:.43),h*.59),cx=w*(mobile?.53:.61),cy=h*(mobile?.61:.58),count=96,steps=140;
    const ct=Math.cos(theta),st=Math.sin(theta),cl=Math.cos(tilt),sl=Math.sin(tilt);
    for(let j=0;j<count;j++){let u=(j/(count-1)-.5)*2;g.beginPath();for(let k=0;k<=steps;k++){let v=k/steps*Math.PI*2,[x,y,z]=point(u,v);let xx=x*ct+z*st,zz=-x*st+z*ct,yy=y*cl-zz*sl,f=1/(1+zz/3.5),X=cx+xx*S*f,Y=cy+yy*S*f;k?g.lineTo(X,Y):g.moveTo(X,Y)}
     let q=j/(count-1),grad=g.createLinearGradient(cx-S,cy-S,cx+S,cy+S);grad.addColorStop(0,"rgba(144,55,58,.38)");grad.addColorStop(.29,`rgba(170,100,89,${.34+q*.3})`);grad.addColorStop(.56,`rgba(108,96,112,${.32+q*.3})`);grad.addColorStop(.84,`rgba(48,81,109,${.28+q*.34})`);grad.addColorStop(1,"rgba(43,63,86,.42)");g.strokeStyle=grad;g.lineWidth=mobile?.78:1.03;g.stroke()}
   }
   function inputMotion(c,kind){const a=canvas(c);if(!a)return;const{g,w,h}=a;g.strokeStyle="#665c6250";g.lineWidth=.55;g.beginPath();g.moveTo(w*.07,h*.53);g.lineTo(w*.93,h*.53);g.moveTo(w*.5,h*.08);g.lineTo(w*.5,h*.92);g.stroke();const arrow=(x,y,dx,dy)=>{g.beginPath();g.moveTo(x-dx*4-dy*2,y-dy*4+dx*2);g.lineTo(x,y);g.lineTo(x-dx*4+dy*2,y-dy*4-dx*2);g.stroke()};arrow(w*.93,h*.53,1,0);arrow(w*.5,h*.08,0,-1);
   if(kind==="wave"){for(let j=0;j<11;j++){g.beginPath();for(let k=0;k<=96;k++){const u=k/96,x=w*(.07+.86*u),y=h*(.53+.20*Math.sin(u*Math.PI*2+phase*.48+j*.105)*(1+.22*Math.sin(phase*.37))+.065*Math.cos(u*Math.PI*4+deform));k?g.lineTo(x,y):g.moveTo(x,y)}g.strokeStyle=`rgba(154,66,68,${.25+j*.046})`;g.lineWidth=.67;g.stroke()}const u=(phase*.12)%1,x=w*(.07+.86*u),y=h*(.53+.20*Math.sin(u*Math.PI*2+phase*.48)*(1+.22*Math.sin(phase*.37))+.065*Math.cos(u*Math.PI*4+deform));g.fillStyle="#9b4647";g.beginPath();g.arc(x,y,1.8,0,Math.PI*2);g.fill()}
   else{for(let j=0;j<8;j++){let q=phase*.37+j*.14,rx=w*.31,ry=h*(.21+.045*Math.cos(phase*.37));g.beginPath();for(let k=0;k<=88;k++){let v=k/88*Math.PI*2,x=Math.cos(v)*rx,y=Math.sin(v)*ry,ca=Math.cos(q),sa=Math.sin(q),xx=w*.5+x*ca-y*sa,yy=h*.53+x*sa*.63+y*ca;k?g.lineTo(xx,yy):g.moveTo(xx,yy)}g.strokeStyle=`rgba(55,84,114,${.25+j*.065})`;g.lineWidth=.63;g.stroke()}const q=phase*.37,rx=w*.31;g.fillStyle="#435b76";g.beginPath();g.arc(w*.5+Math.cos(q)*rx,h*.53+Math.sin(q)*rx*.63,1.8,0,Math.PI*2);g.fill()}}
   inputMotion(document.querySelector('.inset canvas'),"wave");inputMotion(document.querySelector('.signal canvas'),"orbit");
   }
   if(!reduced()&&!document.hidden)schedule()
  }
  function schedule(){if(!raf&&!document.hidden&&visible)raf=requestAnimationFrame(draw)}
  function pause(){if(raf)cancelAnimationFrame(raf);raf=0;}
  if("IntersectionObserver" in window){const observer=new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;if(visible)refresh();else pause();});observer.observe(el);}
  function refresh(){last=0;schedule()}
  function pointer(e){if(e.pointerType==="mouse"){px=e.clientX/innerWidth-.5;py=e.clientY/innerHeight-.5;schedule()}}
  function leave(){px=py=0;schedule()}
  window.addEventListener("scroll",schedule,{passive:true});window.addEventListener("resize",refresh,{passive:true});el.addEventListener("pointermove",pointer,{passive:true});el.addEventListener("pointerleave",leave);document.addEventListener("visibilitychange",()=>{if(document.hidden)pause();else refresh();});if(mq.addEventListener)mq.addEventListener("change",refresh);else mq.addListener?.(refresh);schedule();
})();
