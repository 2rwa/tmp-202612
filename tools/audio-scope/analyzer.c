/* Freestanding C. All signal analysis lives here; no host imports. */
#define N 4096
#define B (N/2+1)
#define PI 3.14159265358979323846
static float input[N], spectrum[B];
static double metrics[4], re[N], im[N], win[N], wr[N/2], wi[N/2];
static double win_sum;
int frame_size(void) { return N; }
float *samples(void) { return input; }
float *magnitudes(void) { return spectrum; }
double *results(void) { return metrics; }

/* Arguments are reduced to [-pi, pi]. */
static double cos_small(double x) {
  double t=1, s=1;
  for(int k=1;k<=12;k++){t *= -x*x/((2*k-1)*(2*k)); s+=t;}
  return s;
}
static void init(void) {
  if(win_sum) return;
  for(int i=0;i<N;i++) {
    int j=i<=N/2?i:N-i;
    win[i]=(1-cos_small(2*PI*j/N))*0.5; win_sum+=win[i];
  }
  for(int i=0;i<N/2;i++){
    double a=2*PI*i/N;
    wr[i]=cos_small(a); wi[i]=-cos_small(PI/2-a);
  }
}
int analyze(int count, double hz) {
  if(count<1 || count>N || !(hz>=1 && hz<=1000000)) return 0;
  init();
  double peak=0, energy=0, mean=0, weights=0;
  for(int i=0;i<count;i++){
    double x=input[i]; if(!__builtin_isfinite(x)) return 0;
    double a=x<0?-x:x;
    if(a>peak) peak=a;
    energy+=x*x;
    mean+=x*win[i]; weights+=win[i];
  }
  mean=weights>0?mean/weights:0;
  for(int i=0,j=0;i<N;i++) {
    re[j]=i<count?(input[i]-mean)*win[i]:0; im[j]=0;
    int bit=N>>1;
    while(bit && (j&bit)){j^=bit;bit>>=1;}
    j^=bit;
  }
  for(int len=2;len<=N;len<<=1){
    int h=len>>1, step=N/len;
    for(int base=0;base<N;base+=len) for(int j=0;j<h;j++){
      int a=base+j,b=a+h,k=j*step;
      double x=wr[k]*re[b]-wi[k]*im[b], y=wr[k]*im[b]+wi[k]*re[b];
      re[b]=re[a]-x; im[b]=im[a]-y; re[a]+=x; im[a]+=y;
    }
  }
  double mass=0,moment=0; int top=1;
  for(int k=0;k<B;k++){
    double a=__builtin_sqrt(re[k]*re[k]+im[k]*im[k]);
    spectrum[k]=weights>0?a*(k==0||k==N/2?1:2)/weights:0;
    if(k>0) {
      if(spectrum[k]>spectrum[top]) top=k;
      mass+=spectrum[k]; moment+=k*spectrum[k];
    }
  }
  metrics[0]=__builtin_sqrt(energy/count); metrics[1]=peak;
  metrics[2]=-1; metrics[3]=-1;
  if(count>=16 && mass>1e-9 && spectrum[top]>1e-9){
    double offset=0;
    if(top>1 && top<N/2){
      double a=spectrum[top-1], b=spectrum[top], c=spectrum[top+1], d=a-2*b+c;
      if(d<0) offset=0.5*(a-c)/d;
    }
    metrics[2]=(top+offset)*hz/N; metrics[3]=moment/mass*hz/N;
  }
  return 1;
}
