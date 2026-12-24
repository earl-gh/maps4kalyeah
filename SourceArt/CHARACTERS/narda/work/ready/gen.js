// node gen.js narda.json out.cs   Writes the numbers of the rig that the live parts need as one C# file
require('../pose_dummy/play/core.js');require('./narda.js');const N=require('./'+process.argv[2]),fs=require('fs'),H=new NardaHero(N);const f=x=>(+(+x).toFixed(4))+'f',v=a=>a.map(f).join(','),nm=b=>N.names.indexOf(b);
const names=N.names.slice(),fl=a=>a.map(x=>v(x)).join(', '),out=[];const need=new Set(['pelvis','spine_01','spine_05','neck_01','neck_02','head']);for(const q of'lr')for(const b of['upperarm','lowerarm','hand','thigh','calf','foot','ball'])need.add(b+'_'+q);const used=names.filter(n=>need.has(n)),C8=['f','fl','l','bl','b','br','r','fr'];for(const c of C8)for(let j=1;j<5;j++)used.push(`skirt_${c}_0${j}`);used.push('pouch_swing');for(const c in N.hair)used.push(`hair_${c}_01`,`hair_${c}_02`);const id=b=>{const i=used.indexOf(b);if(i<0)throw b;return i};
const tp=q=>H.tp[q],sh=['knee_l','knee_r','elbow_l','elbow_r'];H.shapes=H.shapes;H.R=N.names.map(()=>[1,0,0,0,1,0,0,0,1]);H.P=N.H.map(x=>x.slice());H.shapes();
out.push(`// Written by gen.js from the finished rig. Do not edit by hand. Lengths are motion cm, z is up, the face looks along -y.
namespace Kalyeah.Characters.Narda
{
    public static class NardaRigData
    {
        /// <summary>Bones the live parts read or write. The skirt starts at SkirtStart, 8 panels of 4 bones, then the pouch, then 6 hair bones.</summary>
        public static readonly string[] Names = { ${used.map(n=>`"${n}"`).join(', ')} };
        public const int SkirtStart = ${id('skirt_f_01')}, Pouch = ${id('pouch_swing')}, HairStart = ${id('hair_l_01')};
        /// <summary>Rest place of every bone in Names, three numbers a bone.</summary>
        public static readonly float[] Rest = { ${fl(used.map(n=>N.H[nm(n)]))} };
        /// <summary>Skirt lines at rest: 8 panels, 5 points, three numbers a point.</summary>
        public static readonly float[] Skirt = { ${fl(N.skrest.flat())} };
        /// <summary>Balls inside the legs that carry the skirt: bone, then place and size.</summary>
        public static readonly int[] BallBone = { ${N.col.map(c=>id(c[0])).join(', ')} };
        public static readonly float[] Ball = { ${fl(N.col.map(c=>c.slice(1)))} };
        /// <summary>Hair locks left, back, right: three points each, and how much each point follows head, upper neck, lower neck and chest.</summary>
        public static readonly float[] Hair = { ${fl(Object.keys(N.hair).flatMap(c=>N.hair[c].map(q=>q.p)))} };
        public static readonly float[] HairFollow = { ${fl(Object.keys(N.hair).flatMap(c=>N.hair[c].map(q=>q.w)))} };
        /// <summary>Points on the real hands, forearms and slingshot, as bone and offset. Left arm first.</summary>
        public const int TouchLeft = ${tp('l').length};
        public static readonly int[] TouchBone = { ${[...tp('l'),...tp('r')].map(t=>id(t[0])).join(', ')} };
        public static readonly float[] Touch = { ${fl([...tp('l'),...tp('r')].map(t=>t[1]))} };
        public static readonly float[] ElbowAxis = { ${v(N.K.A.l.ax)}, ${v(N.K.A.r.ax)} };
        /// <summary>Bend of knee left, knee right, elbow left, elbow right in the rest pose, degrees.</summary>
        public static readonly float[] RestBend = { ${v(H.SH.map(s=>s.r))} };
    }
}
`);fs.writeFileSync(process.argv[3],out.join(''));console.log(used.length,'bones',fs.statSync(process.argv[3]).size,H.SH.map(s=>s.k+s.r.toFixed(1)).join(' '))
