// A small z-buffer: depth, part, normal and surface coordinates for every point of the picture.
#include <math.h>
#include <string.h>
static inline float mn(float a,float b){return a<b?a:b;} static inline float mx(float a,float b){return a>b?a:b;}
void raster(int W,int H,const float*V,const float*N,const float*U,int nt,const int*T,const int*P,float*D,int*I,float*NO,float*UO){
  for(int t=0;t<nt;t++){
    int a=T[3*t],b=T[3*t+1],c=T[3*t+2]; const float*A=V+3*a,*B=V+3*b,*C=V+3*c;
    float ar=(B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0]); if(fabsf(ar)<1e-9f) continue; float ia=1.f/ar;
    int x0=(int)mx(0,ceilf(mn(A[0],mn(B[0],C[0]))-.5f)),x1=(int)mn(W-1,floorf(mx(A[0],mx(B[0],C[0]))-.5f));
    int y0=(int)mx(0,ceilf(mn(A[1],mn(B[1],C[1]))-.5f)),y1=(int)mn(H-1,floorf(mx(A[1],mx(B[1],C[1]))-.5f));
    for(int y=y0;y<=y1;y++){ float py=y+.5f; for(int x=x0;x<=x1;x++){ float px=x+.5f;
      float w0=((B[0]-px)*(C[1]-py)-(B[1]-py)*(C[0]-px))*ia,w1=((C[0]-px)*(A[1]-py)-(C[1]-py)*(A[0]-px))*ia,w2=1-w0-w1;
      if(w0<0||w1<0||w2<0) continue; float d=w0*A[2]+w1*B[2]+w2*C[2]; int k=y*W+x; if(d>=D[k]) continue; D[k]=d;
      if(I){ I[k]=P[t]; for(int j=0;j<3;j++) NO[3*k+j]=w0*N[3*a+j]+w1*N[3*b+j]+w2*N[3*c+j]; for(int j=0;j<2;j++) UO[2*k+j]=w0*U[2*a+j]+w1*U[2*b+j]+w2*U[2*c+j]; } } } }
}
// is the point seen from the lamp?
void lookup(int n,const float*L,int W,int H,const float*D,float bias,unsigned char*S){
  for(int i=0;i<n;i++){ int x=(int)L[3*i],y=(int)L[3*i+1]; S[i]=(x<0||y<0||x>=W||y>=H)?0:(L[3*i+2]>D[y*W+x]+bias); } }
