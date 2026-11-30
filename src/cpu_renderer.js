const ctx=cv.getContext('2d',{alpha:false});
if(ctx){try{
const dec=(s,T)=>new T(Uint8Array.from(atob(s),c=>c.charCodeAt(0)).buffer);
const pieces=dataset.map(o=>{const v=dec(o.v,Float32Array),idx=dec(o.i,Uint16Array),normal=new Float32Array(idx.length);
 for(let i=0;i<idx.length;i+=3){const a=idx[i]*3,b=idx[i+1]*3,c=idx[i+2]*3,x=v[b]-v[a],y=v[b+1]-v[a+1],z=v[b+2]-v[a+2],u=v[c]-v[a],w=v[c+1]-v[a+1],t=v[c+2]-v[a+2],nx=y*t-z*w,ny=z*u-x*t,nz=x*w-y*u,l=Math.hypot(nx,ny,nz)||1;normal.set([nx/l,ny/l,nz/l],i);}
 return {...o,v,idx,normal,proj:new Float32Array(v.length)};});
let yaw=.47,pitch=.65,zoom=1,angle=0,extent=.73,form='A',drag=null,raf=0;
function draw(){raf=0;const box=cv.getBoundingClientRect(),W=Math.max(200,Math.round(Math.min(1250,box.width))),H=Math.max(200,Math.round(box.height*W/box.width));cv.width=W;cv.height=H;
 const img=ctx.createImageData(W,H),pixels=img.data,zbuf=new Float32Array(W*H);zbuf.fill(-1e6);
 for(let i=0;i<pixels.length;i+=4){pixels[i]=233;pixels[i+1]=240;pixels[i+2]=237;pixels[i+3]=255;}
 const cs=Math.cos(yaw),sn=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch),scale=zoom*Math.min(H/(82+38*extent),W/(112+96*extent));
 for(const b of pieces){const k=b.k,variantB=k.endsWith('_B')||k.startsWith('stop');if((form==='A'&&variantB)||(form==='B'&&(k==='cover'||k==='seal')))continue;
  let [dx,dy,dz]=({gears:[0,0,13],seal:[51,35,7],cover:[79,45,13],screws:[79,45,20],body:[0,0,0]})[b.g];
  dx=dx*extent-39*extent;dy=dy*extent-21*extent;dz=dz*extent+3-8*extent;
  const drive=k==='driver'||k==='drive_shaft',idle=k==='idler'||k==='idle_shaft',theta=drive?angle:idle?-angle:0,ax=drive?-18:idle?18:0,ct=Math.cos(theta),st=Math.sin(theta),pp=b.proj,v=b.v,idc=b.idx,n=b.normal;
  for(let i=0;i<v.length;i+=3){const xx=v[i]-ax,yy=v[i+1],x=ct*xx-st*yy+ax+dx,y=st*xx+ct*yy+dy,z=v[i+2]+dz,dep=x*sn-y*cs;pp[i]=W/2+(x*cs+y*sn)*scale;pp[i+1]=H/2+(dep*sp-z*cp)*scale;pp[i+2]=dep*cp+z*sp;}
  const col=k==='body'?[47,125,130]:k==='driver'||k.startsWith('lower')||k.startsWith('upper')?[213,161,87]:k==='idler'?[118,142,151]:k.startsWith('seal')?[194,113,71]:k.startsWith('screw')?[90,104,111]:[184,198,201];
  for(let i=0;i<idc.length;i+=3){const nx=ct*n[i]-st*n[i+1],ny=st*n[i]+ct*n[i+1],nz=n[i+2],view=nx*sn*cp-ny*cs*cp+nz*sp;if(view<-.001)continue;
   const a=idc[i]*3,m=idc[i+1]*3,c=idc[i+2]*3,x0=pp[a],y0=pp[a+1],z0=pp[a+2],x1=pp[m],y1=pp[m+1],z1=pp[m+2],x2=pp[c],y2=pp[c+1],z2=pp[c+2],den=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2);if(Math.abs(den)<.0001)continue;
   const shade=.53+.40*Math.max(0,-.38*nx-.55*ny+.74*nz)+.22*Math.max(0,.65*nx+.51*ny+.35*nz),spec=15*Math.pow(Math.max(0,view),6);
   const red=col[0]*shade+spec,green=col[1]*shade+spec,blue=col[2]*shade+spec,xmin=Math.max(0,Math.floor(Math.min(x0,x1,x2))),xmax=Math.min(W-1,Math.ceil(Math.max(x0,x1,x2))),ymin=Math.max(0,Math.floor(Math.min(y0,y1,y2))),ymax=Math.min(H-1,Math.ceil(Math.max(y0,y1,y2)));
   for(let y=ymin;y<=ymax;y++)for(let x=xmin;x<=xmax;x++){const u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/den,w=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/den,t=1-u-w;if(u<-.0001||w<-.0001||t<-.0001)continue;const z=u*z0+w*z1+t*z2,pos=y*W+x;if(z<=zbuf[pos])continue;zbuf[pos]=z;const j=4*pos;pixels[j]=red;pixels[j+1]=green;pixels[j+2]=blue;}
  }
 }
 ctx.putImageData(img,0,0);}
