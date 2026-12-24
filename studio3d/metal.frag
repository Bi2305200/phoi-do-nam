#version 330
in vec3 P,N,local,localN;
in vec2 txt;
in float mat,ambient;
uniform float time,width,isArm;
uniform sampler2D skin;
out vec4 frag;
float sq(float a){return a*a;}
float line(float x,float w,float spread){return 1.-smoothstep(w-spread,w+spread,abs(x));}
float speck(vec2 p){return fract(52.982*fract(dot(p,vec2(.0671,.00583))));}
vec3 room(vec3 r,float b){
 float q=.43*sin(time*2.01)+.31*sin(time*3.21);
 float c=cos(q),s=sin(q);
 r.xz=mat2(c,-s,s,c)*r.xz;
 vec3 A=vec3(1.,.96,.90),B=vec3(.82,.90,1.);
 vec3 col=vec3(.004,.003,.003)+.07*smoothstep(-.7,.45,r.y)*B;
 col+=A*1.73*line(r.x+.52*r.y+.03,.29,b+.1)*smoothstep(-.14,.5,r.z);
 col+=A*5.3*line(r.y-.29*r.x-.56,.078,b+.024)*smoothstep(-.58,.72,-r.x);
 col+=B*3.9*line(r.x-.17*r.y-.79,.057,b+.02)*smoothstep(-.9,.03,r.y);
 col+=A*1.15*line(r.x+.34,.26,b+.054)*smoothstep(-.08,.76,-r.z);
 col+=B*2.7*line(r.z-.18*r.y+.87,.073,b+.054)*smoothstep(-.46,.92,r.y);
 col+=vec3(1.3,.84,.54)*.77*line(r.x+.2*r.y+.72,.12,.068+b);
 col+=A*.65*line(r.y+.76,.22,.15+b);
 col+=vec3(3.7)*line(r.y+.84,.018,.015+b);
 col+=vec3(.22,.20,.19)*smoothstep(.24,1.,r.y);
 return col;
}
vec3 tone(vec3 v){
 return pow(clamp((v*(2.51*v+.03))/(v*(2.43*v+.59)+.14),0.,1.),vec3(.454545));
}
void main(){
 vec3 n=normalize(N);
 vec3 v=normalize(vec3(0,0,250.+width)-P);
 if(dot(v,n)<0.)n=-n;
 vec3 L=normalize(vec3(-.5+.34*sin(time*1.26),.7,1.));
 float grain=speck(gl_FragCoord.xy+floor(time*30.))-.5;
 if(mat>2.5){
    vec3 col=texture(skin,txt).rgb;
    float cloth=1.-smoothstep(-87.,-82.,local.y);
    float weave=.012*sin(24.*(local.x*.45+local.y*.65));
    col=mix(col,textureLod(skin,vec2(txt.x,.993),3.4).rgb+vec3(weave+.014*grain),cloth);
    float light=dot(n,L)-dot(normalize(localN),normalize(vec3(-.65,.65,1.)));
    col*=clamp(1.+.33*light,.72,1.34);
    col+=vec3(.105,.075,.04)*pow(max(0.,dot(n,normalize(vec3(-.37,.13,1.)))),14.);
    col*=vec3(.93,.95,.976);
    float u=local.x,y=local.y;
    float ring=exp(-sq((y+1.2)/1.87))*smoothstep(3.,9.,abs(u))*0.50;
    float flower=.56*exp(-sq(length((local.xy-vec2(-4.5,-1.5))*vec2(1.,1.1))/7.7));
    float bud=.51*exp(-sq(length((local.xy-vec2(8.,-1.2))*vec2(1.,1.5))/4.2));
    float under=exp(-sq(y/3.4))*.21;
    col*=1.-min(.83,max(ring,max(flower,bud))+under);
    col+=vec3(.028,.022,.016)*pow(1.-abs(dot(n,v)),2.);
    frag=vec4(col+grain*.009,1.);return;
 }
 float gold=step(1.5,mat);
 float satin=step(.5,mat)*(1.-gold);
 vec3 r=reflect(-v,n);
 float b=.011+.13*satin+.032*gold;
 vec3 radiance=room(r,b);
 float facing=abs(dot(n,v));
 vec3 f0=mix(vec3(.94,.916,.90),vec3(1.,.414,.044),gold);
 vec3 fresnel=mix(f0,vec3(1.),pow(1.-facing,5.));
 float locc=1.;
 if(isArm>.5 && mat<.5){
    vec3 toSkin=normalize(vec3(-local.x*.7,0,-local.z));
    float wall=dot(toSkin,normalize(localN));
    locc=1.-.86*smoothstep(-.53,.93,wall);
    radiance+=vec3(.22,.115,.068)*smoothstep(-.94,.34,wall);
 }
 vec3 diffuse=vec3(.96,.87,.74)*(.079+.172*max(0.,dot(n,L))+.035*sin(txt.y*117.))*satin;
 float spec=pow(max(0.,dot(r,normalize(vec3(-.67,.58,.47)))),180.);
 float sparkle=pow(max(0.,dot(r,normalize(vec3(.47,-.06,.88)))),240.);
 vec3 bright=vec3(11.,9.,6.)*spec+vec3(6.,7.,8.)*sparkle;
 float ao=ambient;
 if(satin>.1)ao*=.48+.52*smoothstep(1.0,3.3,length(local.xy+vec2(5.35,0)));
 vec3 color=tone((radiance*(1.-.69*satin)+diffuse+bright+.011+.043*gold)*fresnel*ao*locc*.62);
 color*=1.-satin*.16*smoothstep(.77,1.,abs(2.*txt.y-1.));
 frag=vec4(color+grain*.012,1.);
}
