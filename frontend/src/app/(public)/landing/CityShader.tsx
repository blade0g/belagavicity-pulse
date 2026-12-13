"use client";
import { useEffect, useRef } from "react";
import * as THREE from "three";

const frag = `precision highp float;
varying vec2 vUv; uniform float uTime,uScroll; uniform vec2 uRes,uMouse;
float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float v=0.,a=.5;for(int i=0;i<5;i++){v+=a*n(p);p*=2.02;a*=.5;}return v;}
float topo(vec2 p){float f=fbm(p*1.6+vec2(uTime*.02,-uTime*.015+uScroll*.4));return smoothstep(.46,.5,abs(fract(f*(12.+uScroll*3.))-.5));}
void main(){
  vec2 asp=vec2(uRes.x/uRes.y,1.); vec2 p=(vUv-.5)*asp; vec2 m=(uMouse-.5)*asp;
  vec2 d=p-m; float r=length(d); p+=d*exp(-r*r*6.)*.12;
  float ab=.004+exp(-r*r*4.)*.012;
  vec3 col=vec3(topo(p+vec2(ab,0.))*.78,topo(p),topo(p-vec2(ab,0.))*.24)*.55;
  col*=.22+exp(-r*r*5.)*1.5;
  vec2 gp=abs(fract(p*14.)-.5); col+=vec3(.5,.6,.4)*smoothstep(.49,.5,max(gp.x,gp.y))*.06;
  col+=vec3(.015); col*=smoothstep(1.4,.2,length((vUv-.5)*asp));
  col+=(h(vUv*uRes+uTime)-.5)*.035;
  gl_FragColor=vec4(col,1.);
}`;

export default function CityShader() {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = ref.current!;
    const renderer = new THREE.WebGLRenderer({ antialias: false });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
    renderer.setSize(el.clientWidth, el.clientHeight);
    el.appendChild(renderer.domElement);
    const scene = new THREE.Scene();
    const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const u = {
      uTime: { value: 0 }, uScroll: { value: 0 },
      uRes: { value: new THREE.Vector2(el.clientWidth, el.clientHeight) },
      uMouse: { value: new THREE.Vector2(0.5, 0.5) },
    };
    const mat = new THREE.ShaderMaterial({
      uniforms: u, depthTest: false, fragmentShader: frag,
      vertexShader: "varying vec2 vUv; void main(){vUv=uv; gl_Position=vec4(position.xy,0.,1.);}",
    });
    scene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat));
    const N = 700, pos = new Float32Array(N * 3);
    for (let i = 0; i < N * 3; i++) pos[i] = i % 3 === 2 ? 0 : Math.random() * 2 - 1;
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    const pts = new THREE.Points(geo, new THREE.PointsMaterial({
      color: 0xc8ff3d, size: 1.6, sizeAttenuation: false, transparent: true,
      opacity: 0.55, depthTest: false, blending: THREE.AdditiveBlending,
    }));
    scene.add(pts);
    let mx = 0.5, my = 0.5, raf = 0;
    const t0 = performance.now();
    const move = (e: MouseEvent) => { mx = e.clientX / window.innerWidth; my = 1 - e.clientY / window.innerHeight; };
    const resize = () => { renderer.setSize(el.clientWidth, el.clientHeight); u.uRes.value.set(el.clientWidth, el.clientHeight); };
    const loop = () => {
      const t = (performance.now() - t0) / 1000;
      u.uTime.value = t; u.uScroll.value = window.scrollY / window.innerHeight;
      u.uMouse.value.x += (mx - u.uMouse.value.x) * 0.06;
      u.uMouse.value.y += (my - u.uMouse.value.y) * 0.06;
      pts.rotation.z = t * 0.01; pts.position.set((u.uMouse.value.x - 0.5) * 0.08, (u.uMouse.value.y - 0.5) * 0.08, 0);
      renderer.render(scene, cam);
      raf = requestAnimationFrame(loop);
    };
    loop();
    window.addEventListener("mousemove", move); window.addEventListener("resize", resize);
    return () => {
      cancelAnimationFrame(raf); window.removeEventListener("mousemove", move); window.removeEventListener("resize", resize);
      geo.dispose(); mat.dispose(); renderer.dispose(); el.removeChild(renderer.domElement);
    };
  }, []);
  return <div ref={ref} style={{ width: "100%", height: "100%" }} />;
}
