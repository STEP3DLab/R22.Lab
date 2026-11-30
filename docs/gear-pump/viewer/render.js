/* Orthographic renderer for the original indexed FreeCAD meshes. All model coordinates are millimetres. */
(function () {
  'use strict';
  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
  const unit = (x, y, z) => {
    const length = Math.hypot(x, y, z) || 1;
    return [x / length, y / length, z / length];
  };
  const LIGHT = unit(-.47, -.62, .77);
  const SMOOTH_LIMIT = Math.cos(32 * Math.PI / 180);
  function decode(base64, ArrayType) {
    const bytes = Uint8Array.from(atob(base64), c => c.charCodeAt(0));
    return new ArrayType(bytes.buffer);
  }
  function createMesh(raw) {
    const v = decode(raw.v, Float32Array);
    const index = decode(raw.i, Uint16Array);
    const faceNormals = new Float32Array(index.length);
    const neighbors = Array.from({length: v.length / 3}, () => []);
    const bounds = [Infinity, Infinity, Infinity, -Infinity, -Infinity, -Infinity];
    for (let i = 0; i < v.length; i += 3) {
      for (let j = 0; j < 3; j++) {
        bounds[j] = Math.min(bounds[j], v[i + j]);
        bounds[j+3] = Math.max(bounds[j+3], v[i + j]);
      }
    }
    for (let i = 0; i < index.length; i += 3) {
      const a = index[i]*3, b = index[i+1]*3, c = index[i+2]*3;
      const x = v[b]-v[a], y = v[b+1]-v[a+1], z = v[b+2]-v[a+2];
      const u = v[c]-v[a], w = v[c+1]-v[a+1], t = v[c+2]-v[a+2];
      faceNormals.set(unit(y*t-z*w, z*u-x*t, x*w-y*u), i);
      for (let j = 0; j < 3; j++) neighbors[index[i+j]].push(i);
    }
    // Average adjacent normals only across shallow dihedral angles; retain sharp machined edges.
    const corners = new Float32Array(index.length*6);
    for (let at = 0; at < index.length; at++) {
      const face = at - at%3, vertex = index[at], offset = at*6;
      const fx=faceNormals[face], fy=faceNormals[face+1], fz=faceNormals[face+2];
      let nx=0, ny=0, nz=0;
      for (const other of neighbors[vertex]) {
        const ox=faceNormals[other], oy=faceNormals[other+1], oz=faceNormals[other+2];
        if (fx*ox+fy*oy+fz*oz < SMOOTH_LIMIT) continue;
        nx+=ox; ny+=oy; nz+=oz;
      }
      corners.set(v.subarray(vertex*3,vertex*3+3), offset);
      corners.set(unit(nx,ny,nz),offset+3);
    }
    return {key:raw.k, group:raw.g, v, index, faceNormals, bounds, corners, projected:new Float32Array(v.length)};
  }

  const materials = {
    case: [[.12,.39,.40],.44], driver: [[.77,.47,.18],.85], idler: [[.39,.49,.53],.86],
    metal: [[.64,.70,.70],.78], fastener: [[.32,.38,.39],.85], brass: [[.64,.41,.16],.76],
    seal: [[.64,.30,.14],.25], ring: [[.29,.38,.37],.18], support: [[.82,.46,.13],.73],
    quiet: [[.58,.68,.66],.36]
  };
  function appearance(key, focus) {
    if (focus && key==='body') return materials.quiet;
    if (key==='body') return materials.case;
    if (key==='seal') return focus ? materials.support : materials.seal;
    if (key==='seal_B') return materials.ring;
    if (key.startsWith('stop')) return focus ? materials.support : materials.brass;
    if (key==='driver'||key==='idler') return materials[key];
    if (key.startsWith('screw')) return materials.fastener;
    if (key.startsWith('upper')||key.startsWith('lower')) return materials.brass;
    return materials.metal;
  }
  function placeMeshes(meshes, state) {
    const {form, focus, spread, turn} = state;
    const groups = {body:[0,0,0],gears:[0,0,18],seal:[43,25,25],cover:[89,43,39],screws:[89,43,64]};
    const poses=[];
    for (const mesh of meshes) {
      const key=mesh.key, forB=key.endsWith('_B')||key.startsWith('stop');
      if ((form==='A'&&forB)||(form==='B'&&(key==='cover'||key==='seal'))) continue;
      if (focus && !(key==='body'||key.startsWith('seal')||key.startsWith('stop'))) continue;
      let shift=groups[mesh.group];
      if (focus) shift = key==='body' ? [0,0,0] : [0,0,10];
      const forward=key==='driver'||key==='drive_shaft', reverse=key==='idler'||key==='idle_shaft';
      const angle=forward ? turn : (reverse ? -turn : 0);
      const axis=forward ? -18 : (reverse ? 18 : 0);
      const c=Math.cos(angle), s=Math.sin(angle), dx=spread*shift[0]+axis*(1-c);
      const dy=spread*shift[1]-axis*s, dz=spread*shift[2];
      const matrix=new Float32Array([c,s,0,0,-s,c,0,0,0,0,1,0,dx,dy,dz,1]);
      poses.push({mesh,matrix,c,s,dx,dy,dz,material:appearance(key,focus)});
    }
    return poses;
  }
  function frame(poses, yaw, pitch, width, height, zoom, forLight) {
    const cy=Math.cos(yaw), sy=Math.sin(yaw), cp=Math.cos(pitch), sp=Math.sin(pitch);
    const right=[cy,sy,0], up=[-sy*sp,cy*sp,cp], towards=[sy*cp,-cy*cp,sp];
    let x0=Infinity,x1=-Infinity,y0=Infinity,y1=-Infinity,z0=Infinity,z1=-Infinity;
    for (const {mesh,c,s,dx,dy,dz} of poses) {
      const b=mesh.bounds;
      for (const x of [b[0],b[3]]) for(const y of [b[1],b[4]]) for(const z of [b[2],b[5]]) {
        const xx=c*x-s*y+dx, yy=s*x+c*y+dy, zz=z+dz;
        const h=xx*cy+yy*sy, v=xx*up[0]+yy*up[1]+zz*cp, d=xx*towards[0]+yy*towards[1]+zz*sp;
        x0=Math.min(x0,h); x1=Math.max(x1,h); y0=Math.min(y0,v); y1=Math.max(y1,v);
        z0=Math.min(z0,d); z1=Math.max(z1,d);
      }
    }
    const usableWidth=forLight ? .91 : .93;
    const usableHeight=forLight ? .91 : .91;
    const scale=Math.min(width*usableWidth/Math.max(1,x1-x0),height*usableHeight/Math.max(1,y1-y0))*zoom;
    const sx=2*scale/width,sy2=2*scale/height;
    const sz=2/(z1-z0+(forLight?53:230));
    const tx=-(x0+x1)*.5*sx,ty=-(y0+y1)*.5*sy2+(forLight?0:.012);
    const tz=(z0+z1)*.5*sz;
    const matrix=new Float32Array([
      right[0]*sx,up[0]*sy2,-towards[0]*sz,0,
      right[1]*sx,up[1]*sy2,-towards[1]*sz,0,
      right[2]*sx,up[2]*sy2,-towards[2]*sz,0,tx,ty,tz,1
    ]);
    return {right,up,towards,matrix};
  }

  const vertexShader=`
    attribute vec3 position;
    attribute vec3 normal;
    uniform mat4 model;
    uniform mat4 projection;
    uniform mat4 lightProjection;
    varying vec3 vNormal;
    varying vec3 shadowCoord;
    varying vec3 worldCoord;
    void main() {
      vec4 world=model*vec4(position,1.0);
      vNormal=mat3(model)*normal;
      worldCoord=world.xyz;
      shadowCoord=(lightProjection*world).xyz*.5+.5;
      gl_Position=projection*world;
    }`;
  const depthVertex=`
    attribute vec3 position;
    uniform mat4 model;
    uniform mat4 projection;
    void main(){gl_Position=projection*model*vec4(position,1.0);}`;
  const depthFragment=`
    precision highp float;
    void main(){
      vec2 encoded=fract(clamp(gl_FragCoord.z,0.0,.99999)*vec2(1.,255.));
      encoded.x-=encoded.y/255.;
      gl_FragColor=vec4(encoded,0.,1.);
    }`;
  const surfaceFragment=`
    precision highp float;
    uniform sampler2D depthMap;
    uniform vec3 camera;
    uniform vec3 color;
    uniform float metal;
    uniform float ground;
    uniform float texel;
    varying vec3 vNormal;
    varying vec3 shadowCoord;
    varying vec3 worldCoord;
    const vec3 L=normalize(vec3(-.47,-.62,.77));
    float visibility(vec3 n) {
      if(shadowCoord.x<=0.||shadowCoord.y<=0.||shadowCoord.z<=0.||shadowCoord.x>=1.||shadowCoord.y>=1.)return 1.;
      float bias=.00075+.0019*(1.-max(0.,dot(n,L)));
      float total=0.;
      for(int x=-1;x<=1;x++){
        for(int y=-1;y<=1;y++){
          vec4 z=texture2D(depthMap,shadowCoord.xy+vec2(float(x),float(y))*texel*1.6);
          float sampleDepth=dot(z.rg,vec2(1.,1./255.));
          total+=sampleDepth>1. ? 1. : step(shadowCoord.z-bias,sampleDepth);
        }
      }
      return total/9.;
    }
    void main(){
      vec3 n=normalize(vNormal);
      float vis=visibility(n);
      if(ground>.5){
        float alpha=.135*(1.-vis);
        if(alpha<.002)discard;
        gl_FragColor=vec4(.18,.29,.25,alpha);
        return;
      }
      float nl=max(0.,dot(n,L));
      float sky=clamp(n.z*.5+.5,0.,1.);
      vec3 refl=reflect(-camera,n);
      float topPanel=smoothstep(.45,.97,dot(refl,normalize(vec3(-.48,.15,.86))));
      float sidePanel=smoothstep(.65,.985,dot(refl,normalize(vec3(.68,-.56,.4))));
      float source=pow(max(0.,dot(n,normalize(camera+L))),mix(19.,75.,metal));
      float rim=pow(1.-max(0.,dot(n,camera)),4.0);
      vec3 lit=color*(.45+.24*sky+.44*nl*(.28+.72*vis));
      lit+=metal*(.05+.34*topPanel+.23*sidePanel)*mix(vec3(.82,.91,.93),color,.56);
      lit+=vec3(1.,.94,.82)*source*(.15+.43*metal)*(.35+.65*vis);
      lit+=vec3(.06,.10,.09)*rim;
      gl_FragColor=vec4(clamp(lit,0.,1.),1.);
    }`;
  function compile(gl, type, text) {
    const shader=gl.createShader(type);
    gl.shaderSource(shader,text); gl.compileShader(shader);
    if (!gl.getShaderParameter(shader,gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(shader));
    return shader;
  }
  function program(gl, vertex, fragment, inputs) {
    const out=gl.createProgram();
    const v=compile(gl,gl.VERTEX_SHADER,vertex), f=compile(gl,gl.FRAGMENT_SHADER,fragment);
    gl.attachShader(out,v); gl.attachShader(out,f); gl.linkProgram(out);
    gl.deleteShader(v); gl.deleteShader(f);
    if (!gl.getProgramParameter(out,gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(out));
    const locations={program:out,position:gl.getAttribLocation(out,'position'),normal:gl.getAttribLocation(out,'normal')};
    for (const name of inputs) locations[name]=gl.getUniformLocation(out,name);
    return locations;
  }
  function hardware(canvas,meshes) {
    const gl=canvas.getContext('webgl',{alpha:true,antialias:true,premultipliedAlpha:false,powerPreference:'low-power'});
    if (!gl) return null;
    const depth=program(gl,depthVertex,depthFragment,['model','projection']);
    const surface=program(gl,vertexShader,surfaceFragment,['model','projection','lightProjection','camera','color','metal','ground','depthMap','texel']);
    function buffer(data) {
      const b=gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER,b); gl.bufferData(gl.ARRAY_BUFFER,data,gl.STATIC_DRAW); return b;
    }
    const buffers=new Map(meshes.map(m=>[m.key,buffer(m.corners)]));
    const plane=[];
    for(const [x,y] of [[-260,-260],[260,-260],[260,260],[-260,-260],[260,260],[-260,260]]) plane.push(x,y,-20.12,0,0,1);
    const planeBuffer=buffer(new Float32Array(plane));
    const dimension=Math.min(1024,gl.getParameter(gl.MAX_TEXTURE_SIZE),gl.getParameter(gl.MAX_RENDERBUFFER_SIZE));
    const target=gl.createFramebuffer(), texture=gl.createTexture(), depthBuffer=gl.createRenderbuffer();
    gl.bindTexture(gl.TEXTURE_2D,texture);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,dimension,dimension,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
    for(const p of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D,p,gl.NEAREST);
    for(const p of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D,p,gl.CLAMP_TO_EDGE);
    gl.bindRenderbuffer(gl.RENDERBUFFER,depthBuffer); gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT16,dimension,dimension);
    gl.bindFramebuffer(gl.FRAMEBUFFER,target);
    gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,texture,0);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,depthBuffer);
    if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE) throw new Error('Incomplete shadow buffer');
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    function bind(stage,b) {
      gl.bindBuffer(gl.ARRAY_BUFFER,b);
      gl.enableVertexAttribArray(stage.position);gl.vertexAttribPointer(stage.position,3,gl.FLOAT,false,24,0);
      if(stage.normal>=0) {gl.enableVertexAttribArray(stage.normal);gl.vertexAttribPointer(stage.normal,3,gl.FLOAT,false,24,12);}
    }
    let cachedShadow='',light;
    return function draw(poses,cam,size,state) {
      gl.enable(gl.DEPTH_TEST); gl.depthMask(true); gl.disable(gl.BLEND);gl.disable(gl.CULL_FACE);
      const key=[state.form,state.focus,state.spread,state.turn].join(',');
      if(cachedShadow!==key) {
        light=frame(poses,Math.atan2(LIGHT[0],-LIGHT[1]),Math.asin(LIGHT[2]),dimension,dimension,1,true);
        gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,null);
        gl.bindFramebuffer(gl.FRAMEBUFFER,target);gl.viewport(0,0,dimension,dimension);
        gl.clearColor(1,1,1,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
        gl.useProgram(depth.program);gl.uniformMatrix4fv(depth.projection,false,light.matrix);
        for(const p of poses) {
          bind(depth,buffers.get(p.mesh.key));gl.uniformMatrix4fv(depth.model,false,p.matrix);
          gl.drawArrays(gl.TRIANGLES,0,p.mesh.index.length);
        }
        cachedShadow=key;
      }
      gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.viewport(0,0,size.width,size.height);
      gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
      gl.useProgram(surface.program);
      gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,texture);
      gl.uniform1i(surface.depthMap,0);gl.uniform1f(surface.texel,1/dimension);
      gl.uniformMatrix4fv(surface.projection,false,cam.matrix);gl.uniformMatrix4fv(surface.lightProjection,false,light.matrix);
      gl.uniform3fv(surface.camera,cam.towards);gl.uniform1f(surface.ground,0);
      for(const p of poses) {
        bind(surface,buffers.get(p.mesh.key));gl.uniformMatrix4fv(surface.model,false,p.matrix);
        gl.uniform3fv(surface.color,p.material[0]);gl.uniform1f(surface.metal,p.material[1]);
        gl.drawArrays(gl.TRIANGLES,0,p.mesh.index.length);
      }
      if(state.pitch>.15) {
        bind(surface,planeBuffer);gl.uniformMatrix4fv(surface.model,false,IDENTITY);gl.uniform1f(surface.ground,1);
        gl.enable(gl.BLEND);gl.blendFuncSeparate(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA,gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
        gl.drawArrays(gl.TRIANGLES,0,6);gl.disable(gl.BLEND);
      }
    };
  }
  const IDENTITY = new Float32Array([1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]);

  /* Raster fallback. It receives exactly the same meshes, rigid transforms and camera as WebGL. */
  function software(canvas) {
    const ctx=canvas.getContext('2d',{alpha:true});
    if(!ctx) return null;
    let img,zbuf;
    return function draw(poses,cam,{width:W,height:H}) {
      if(!img||img.width!==W||img.height!==H) {img=ctx.createImageData(W,H);zbuf=new Float32Array(W*H);}
      img.data.fill(0);zbuf.fill(-Infinity);
      const m=cam.matrix, pixels=img.data;
      const [vx,vy,vz]=cam.towards;
      for(const p of poses) {
        const {mesh,c,s,dx,dy,dz,material}=p, {v,index,faceNormals,projected}=mesh;
        for(let i=0;i<v.length;i+=3) {
          const x=c*v[i]-s*v[i+1]+dx,y=s*v[i]+c*v[i+1]+dy,z=v[i+2]+dz;
          projected[i]=(m[0]*x+m[4]*y+m[8]*z+m[12]+1)*W*.5;
          projected[i+1]=(1-m[1]*x-m[5]*y-m[9]*z-m[13])*H*.5;
          projected[i+2]=x*vx+y*vy+z*vz;
        }
        const [base,metal]=material;
        for(let i=0;i<index.length;i+=3) {
          const nx=c*faceNormals[i]-s*faceNormals[i+1],ny=s*faceNormals[i]+c*faceNormals[i+1],nz=faceNormals[i+2];
          const facing=nx*vx+ny*vy+nz*vz;
          if(facing<-.0001)continue;
          const a=index[i]*3,b=index[i+1]*3,k=index[i+2]*3;
          const ax=projected[a],ay=projected[a+1],az=projected[a+2],bx=projected[b],by=projected[b+1],bz=projected[b+2],cx=projected[k],cy=projected[k+1],cz=projected[k+2];
          const den=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy);
          if(Math.abs(den)<.00001) continue;
          const inv=1/den,ux=(by-cy)*inv,uy=(cx-bx)*inv,wx=(cy-ay)*inv,wy=(ax-cx)*inv;
          const xmin=Math.max(0,Math.floor(Math.min(ax,bx,cx))),xmax=Math.min(W-1,Math.ceil(Math.max(ax,bx,cx)));
          const ymin=Math.max(0,Math.floor(Math.min(ay,by,cy))),ymax=Math.min(H-1,Math.ceil(Math.max(ay,by,cy)));
          const light=.47+.22*(nz*.5+.5)+.46*Math.max(0,nx*LIGHT[0]+ny*LIGHT[1]+nz*LIGHT[2]);
          const edge=(.035+.14*Math.pow(Math.max(0,facing),8))*metal;
          const rr=255*(base[0]*light+edge),gg=255*(base[1]*light+edge),bb=255*(base[2]*light+edge);
          for(let y=ymin;y<=ymax;y++) {
            let u=(xmin+.5-cx)*ux+(y+.5-cy)*uy,w=(xmin+.5-cx)*wx+(y+.5-cy)*wy;
            for(let x=xmin;x<=xmax;x++,u+=ux,w+=wx) {
              const t=1-u-w;
              if(u<-.0001||w<-.0001||t<-.0001)continue;
              const z=u*az+w*bz+t*cz,at=y*W+x;
              if(z<=zbuf[at])continue;
              zbuf[at]=z;
              const j=4*at;pixels[j]=rr;pixels[j+1]=gg;pixels[j+2]=bb;pixels[j+3]=255;
            }
          }
        }
      }
      ctx.putImageData(img,0,0);
    };
  }
  window.PumpRenderer={clamp,createMesh,placeMeshes,frame,hardware,software};
})();
