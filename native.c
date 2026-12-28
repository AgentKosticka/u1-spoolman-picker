typedef void *P;
typedef unsigned long U;
extern char state[];
extern P button(P),label(P),target(P);
extern U getdata(P);
extern int theme(void),openfile(const char*,int,...),readfile(int,P,int),closefile(int),writefile(int,P,int);
extern void bg(P,int,int);
extern void reset(P),style(P,P,int),radius(P,int,int),size(P,int,int),align(P,int,int,int),
 text(P,const char*),center(P),color(P,int,int),setdata(P,U),listen(P,void(*)(P),int,P),check(P,int,int),clean(P);
static P tab,normal,selected,font;
static P list(void){return *(P*)(state+0x78);}
static P tile(P parent,const char *name,int pos,void(*fn)(P),U id){
 P b=button(parent);
 reset(b);style(b,normal,0);style(b,selected,1);
 radius(b,12,0);radius(b,12,1);
 if(pos<0){size(b,109,52);align(b,0,4,172);}
 else{size(b,166,60);align(b,0,174*(pos%2),68*(pos/2));}
 P l=label(b);text(l,name);style(l,font,0);center(l);
 color(b,theme(),0);setdata(b,id);
 if(fn)listen(b,fn,7,0);
 return b;
}

#define DIR "/tmp/u1-picker/"
struct row {unsigned id,rgb;char title[64];};
static struct row rows[64];
// Stock details stores the zero-based pencil selection at +0x10.
// Only the GUI thread accesses widgets. The worker performs the network calls.
extern P timer_create_ui(void (*callback)(P),unsigned,P);
extern void timer_delete_ui(P),close_details(void);
extern int hidden(P,int);
static P active_timer,editor;
static unsigned tool,ticks;
static void show(P);
static void cancel_wait(void){
 if(active_timer)timer_delete_ui(active_timer);
 active_timer=0;
}
static void failure(const char *msg){
 clean(list());
 tile(list(),msg,0,0,0);
 tile(list(),"Back",1,show,0);
}
static int equals(const char *a,const char *b){
 while(*a && *a==*b){a++;b++;}
 return *a==*b;
}
static void poll_result(P timer){
 if(timer!=active_timer)return;
 if(editor!=*(P*)(state+0x250) || !editor || tool!=(unsigned char)state[0x10]){
  cancel_wait();return;
 }
 int pending=openfile(DIR "request",0);
 if(pending>=0){
  closefile(pending);
  if(++ticks<300)return;
  cancel_wait();failure("Timed out");return;
 }
 cancel_wait();
 char msg[64]={0};
 int f=openfile(DIR "status",0);
 int n=f<0?0:readfile(f,msg,63);
 if(f>=0)closefile(f);
 if(n>0 && (equals(msg,"Assigned") || equals(msg,"Already set"))){
  // Stock back action destroys both details pages without saving the draft.
  close_details();
  return;
 }
 failure(n>0?msg:"Unavailable");
}
int on_back(P page,int flag){
 if(active_timer && page==*(P*)(state+0x238))return 1;
 return hidden(page,flag);
}
static void choose(P event){
 U index=getdata(target(event));
 if(index>=64 || active_timer)return;
 tool=(unsigned char)state[0x10];
 editor=*(P*)(state+0x250);
 if(tool>=4 || !editor){failure("Unknown tool");return;}
 unsigned req[2]={tool,rows[index].id};
 int f=openfile(DIR "request",1|64|128,0600);
 int n=f<0?0:writefile(f,req,8);
 if(f>=0)closefile(f);
 if(n!=8){failure("Busy");return;}
 clean(list());
 tile(list(),"Assigning...",0,0,0);
 ticks=0;
 active_timer=timer_create_ui(poll_result,100,0);
}
static void show(P event){
 (void)event;
 if(active_timer)return;
 for(int i=0;i<3;i++)check(((P*)(state+0x60))[i],1,0);
 check(tab,1,1);
 clean(list());
 for(int i=0;i<27;i++)((P*)(state+0x80))[i]=0;
 int fd=openfile(DIR "rows",0);
 int bytes=fd<0?0:readfile(fd,rows,sizeof rows);
 if(fd>=0)closefile(fd);
 int count=bytes>0?bytes/sizeof rows[0]:0;
 if(!count)tile(list(),"Offline",0,0,0);
 for(int i=0;i<count;i++){
  rows[i].title[63]=0;
  P b=tile(list(),rows[i].title,i,choose,i);
  P dot=button(b);reset(dot);size(dot,12,12);radius(dot,6,0);
  style(dot,normal,0);bg(dot,rows[i].rgb,0);align(dot,0,3,3);
 }
}
void restore(P parent){cancel_wait();if(tab)check(tab,1,0);clean(parent);}
P install(P parent,P *styles){
 cancel_wait();
 normal=styles[0];selected=styles[1];font=styles[2];
 tab=tile(parent,"Spoolman",-1,show,0);
 return *(P*)(state+0x250);
}
__asm__(".text\n.global entry\nentry:\nmov x0,x21\nadd x1,sp,#0x78\nb install\n");

