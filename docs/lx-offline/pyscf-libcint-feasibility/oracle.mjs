const solve=(R)=>{
const e=[3.42525091,0.62391373,0.16885540], c=[.15432897,.53532814,.44463454],w=e.map((a,i)=>c[i]*(2*a/Math.PI)**.75);
const F=t=>{let a=1,s=1;for(let n=1;n<100;n++){a*=-t/n;s+=a/(2*n+1);if(Math.abs(a)<1e-17)break}return s};
const one=(i,j)=>{let s=0,h=0,T=0,V=0;for(let p=0;p<3;p++)for(let q=0;q<3;q++){let a=e[p],b=e[q],u=a+b,m=a*b/u,d=(i-j)*R,P=(a*i+b*j)*R/u,K=Math.exp(-m*d*d),s0=(Math.PI/u)**1.5*K,wt=w[p]*w[q];s+=wt*s0;T+=wt*m*(3-2*m*d*d)*s0;V-=wt*2*Math.PI/u*K*(F(u*P*P)+F(u*(P-R)**2))}return [s,T+V,T,V]};
const eri=(i,j,k,l)=>{let t=0;for(let n=0;n<3;n++)for(let m=0;m<3;m++)for(let r=0;r<3;r++)for(let z=0;z<3;z++){let a=e[n],b=e[m],c=e[r],d=e[z],p=a+b,q=c+d,P=(a*i+b*j)*R/p,Q=(c*k+d*l)*R/q;t+=w[n]*w[m]*w[r]*w[z]*2*Math.PI**2.5/(p*q*Math.sqrt(p+q))*Math.exp(-(a*b/p*(i-j)**2+c*d/q*(k-l)**2)*R*R)*F(p*q/(p+q)*(P-Q)**2)}return t};
let [s,h]=one(0,0),[s1,h1]=one(0,1),J=0;
for(let i=0;i<2;i++)for(let j=0;j<2;j++)for(let k=0;k<2;k++)for(let l=0;l<2;l++)J+=eri(i,j,k,l);
const E=2*(h+h1)/(s+s1)+J/(4*(s+s1)**2)+1/R;
return {R,E,terms:[...[0,1,2,3].flatMap(i=>{let l=one(i>>1,i&1);return [l[0]/s,l[2]/s,l[3]/s]}),...Array.from({length:16},(_,i)=>eri(i>>3,(i>>2)&1,(i>>1)&1,i&1)/(s*s))],overlap:s1/s,Pprimitive:s,oneElectron:2*(h+h1)/(s+s1), J:J/(4*(s+s1)**2),nuclear:1/R};
};
export const references=[.68,.74,.85].map(r=>solve(r/.52917721092));
