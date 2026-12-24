#version 330
in vec2 coord;
out vec4 outCol;
uniform float time,arm;
float noise(vec2 p){return fract(52.982*fract(dot(p,vec2(.0671,.00583))));}
void main(){
 vec2 uv=coord*vec2(.5625,1.);
 vec2 k=uv+vec2(.45,-.51);
 float a=uv.y-.75*uv.x+.08*sin(time*1.1)-.20+.19*sin(uv.x*4.+time*.55);
 float rr=.23+.42*sin(2.*uv.y+time*.73);
 float light=exp(-abs(a-.45)*5.)*.36+.08*exp(-abs(a+.34)*7.)+.36*exp(-dot(k,k)*1.65);
 vec3 c=vec3(.023,.022,.026)+vec3(.29,.294,.31)*light;
 c+=vec3(.12,.079,.043)*exp(-length(uv-vec2(.35,-.3))*2.9);
 c+=arm*(vec3(.164,.125,.085)*smoothstep(-.37,.14,-uv.x+.09*uv.y)+vec3(.27,.21,.16)*exp(-abs(uv.x+.1-.44*uv.y-rr*.4)*9.));
 c*=1.-.35*dot(uv,uv);
 c+=(noise(gl_FragCoord.xy+floor(time*30.))-.5)*.012;
 outCol=vec4(c,1.);
}
