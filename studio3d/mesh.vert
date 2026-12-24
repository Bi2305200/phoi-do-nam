#version 330
in vec3 pos, normal;
in vec2 uv;
in float material, ao;
uniform mat3 R;
uniform vec3 aim;
uniform vec2 offset;
uniform float width;
out vec3 P, N, local, localN;
out vec2 txt;
out float mat, ambient;
void main(){
 P=R*(pos-aim);
 N=R*normal;local=pos;localN=normal;
 float d=1.-P.z/(250.+width);
 gl_Position=vec4(P.xy*vec2(2.,1.125)/width+offset*d*2.,-P.z/250.,d);
 txt=uv;mat=material;ambient=ao;
}
