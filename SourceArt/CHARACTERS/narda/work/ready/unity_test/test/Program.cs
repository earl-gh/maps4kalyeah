using System; using System.IO; using System.Diagnostics; using Kalyeah.Characters.Narda; using V3=Kalyeah.Characters.Narda.NardaMotion.V3; using Q4=Kalyeah.Characters.Narda.NardaMotion.Q4;
static class Program{
 static float[][] Load(string f){var b=File.ReadAllBytes(f);int w=1+59*12+14;var a=new float[b.Length/4/w][];for(int i=0;i<a.Length;i++){a[i]=new float[w];Buffer.BlockCopy(b,i*w*4,a[i],0,w*4);}return a;}
 static Q4 Rot(float[] a,int o)=>Q4.Frame(new V3(a[o],a[o+3],a[o+6]),new V3(a[o+1],a[o+4],a[o+7]),new V3(a[o+2],a[o+5],a[o+8]));
 static float Ang(Q4 a,Q4 b){float d=MathF.Abs(a.x*b.x+a.y*b.y+a.z*b.z+a.w*b.w);return 2*MathF.Acos(MathF.Min(d,1))*180/MathF.PI;}
 static float[,] lv=new float[8,4];static int[,] lf=new int[8,4];
 static V3 Tip(NardaMotion m,int c,Func<int,Q4> r){V3 p=default;for(int j=0;j<4;j++){int o=(c*5+j)*3;var s=NardaRigData.Skirt;p+=r(NardaRigData.SkirtStart+c*4+j)*new V3(s[o+3]-s[o],s[o+4]-s[o+1],s[o+5]-s[o+2]);}return p;}
 static void Main(string[] g){var F=Load(g[0]);if(g[1]=="rig"){Rig.Run(F,(a,o)=>Rot(a,o),Array.ConvertAll(File.ReadAllText("../par.txt").Split(','),int.Parse));return;}int skip=int.Parse(g[1]);var m=new NardaMotion{ArmBase=18};int nb=NardaRigData.SkirtStart;
  float hem=0,hemA=0,hair=0,pouch=0,hand=0,vol=0;double t=0,tm=0;int n=0;string w="";var sw=new Stopwatch();long mem=0;
  for(int f=0;f<F.Length;f+=skip){var a=F[f];bool first=a[0]==1;if(first||(skip>1&&f>0&&F[f-1][0]==1)){if(!first&&skip>1){}m.Reset();}
   for(int i=0;i<nb;i++){int o=1+i*12;m.P[i]=new V3(a[o],a[o+1],a[o+2]);m.R[i]=Rot(a,o+3);}
   if(f==0){m.Step(1/60f);m.Reset();}
   if(f==skip*4)mem=GC.GetAllocatedBytesForCurrentThread();sw.Restart();m.Step(skip/60f);sw.Stop();double q=sw.Elapsed.TotalMilliseconds;if(f>600){t+=q;tm=Math.Max(tm,q);n++;}
   for(int c=0;c<8;c++){float d=(Tip(m,c,i=>m.R[i])-Tip(m,c,i=>Rot(a,1+i*12+3))).Len;hemA+=d/8/(F.Length/skip);if(d>hem){hem=d;w="hem at "+f+" panel "+c;}}
   for(int c=0;c<8;c++)for(int j=0;j<4;j++){float d=Ang(m.R[nb+c*4+j],Rot(a,1+(nb+c*4+j)*12+3));if(d>lv[c,j]+.05f){if(lv[c,j]<.1f)lf[c,j]=f;lv[c,j]=d;}}
   for(int i=0;i<6;i++)hair=MathF.Max(hair,Ang(m.R[NardaRigData.HairStart+i],Rot(a,1+(NardaRigData.HairStart+i)*12+3)));pouch=MathF.Max(pouch,Ang(m.R[NardaRigData.Pouch],Rot(a,1+NardaRigData.Pouch*12+3)));
   int e=1+59*12;for(int q2=0;q2<2;q2++){int U=Array.IndexOf(NardaRigData.Names,"upperarm_"+"lr"[q2]);V3 A=m.P[U],E=m.P[Array.IndexOf(NardaRigData.Names,"lowerarm_"+"lr"[q2])],W=m.P[Array.IndexOf(NardaRigData.Names,"hand_"+"lr"[q2])];var k=m.Arm[q2];V3 h=A+k.Shoulder*(E+k.Elbow*(W-E)-A);float d=(h-new V3(a[e+q2*5],a[e+q2*5+1],a[e+q2*5+2])).Len;if(d>hand){hand=d;w+=" hand "+q2+" at "+f;}}
   for(int k=0;k<4;k++)vol=MathF.Max(vol,MathF.Abs(m.Volume[k]-a[e+10+k]));}
  if(g.Length>2)for(int j=0;j<4;j++){var l="";for(int c=0;c<8;c++)l+=lv[c,j].ToString("F1")+"@"+lf[c,j]+"  ";Console.WriteLine("level "+j+": "+l);}
  Console.WriteLine($"{60/skip} pictures a second: hem differs most {hem:F3} cm, mean {hemA:F3} | hair {hair:F3} deg | pouch {pouch:F3} deg | hand {hand:F3} cm | shapes {vol:F4} | time {t/n:F3} ms, most {tm:F2} | {w}");}
}
