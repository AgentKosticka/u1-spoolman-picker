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
static unsigned pick,tool,changed;
// Same arguments as the stock pencil callback at 0x123240.
typedef struct { unsigned words[6]; } Colors;
extern Colors live_colors(unsigned);
extern char overview[];
extern void details(unsigned,char*,char*,char*,Colors*,unsigned,double);
extern int hidden(P,int);
int on_back(P page,int flag){
 int h=hidden(page,flag);
 if(!changed || page!=*(P*)(state+0x238) || (h&255))return h;
 int pending=openfile(DIR "request",0);
 if(pending>=0){closefile(pending);return 1;}
 changed=0;
 char result[9]={0};
 int f=openfile(DIR "status",0);
 if(f<0)return h;
 int n=readfile(f,result,9);closefile(f);
 if(n!=8)return h;
 for(int i=0;i<8;i++)if(result[i]!="Assigned"[i])return h;
 unsigned t=(unsigned char)state[0x10];
 if(t!=tool || t>=4 || !overview[0x20+t])return h;
 Colors c=live_colors(t);
 details(t,overview+0x160+32*t,overview+0xe0+32*t,overview+0x60+32*t,
         &c,overview[0x50+t],((double*)(overview+0x30))[t]);
 return h;
}
static void show(P);
static void result(P event){
 (void)event;
 char msg[64]={0};
 int f=openfile(DIR "status",0);
 int n=f<0?0:readfile(f,msg,63);
 int pending=openfile(DIR "request",0);
 if(pending>=0)closefile(pending);
 if(f>=0)closefile(f);
 clean(list());
 tile(list(),pending>=0?"Checking":n>0?msg:"Unavailable",0,0,0);
 tile(list(),"Refresh",1,result,0);
 tile(list(),"Back",2,show,0);
}
static void apply(P event){
 (void)event;
 unsigned req[2]={tool,rows[pick].id};
 int f=openfile(DIR "request",1|64|128,0600);
 int n=f<0?0:writefile(f,req,8);
 if(f>=0)closefile(f);
 clean(list());
 changed=n==8;
 tile(list(),n==8?"Sent":"Busy",0,0,0);
 tile(list(),"Check result",1,result,0);
}
static void confirm(P event){
 tool=getdata(target(event));
 if(tool>=4)return;
 clean(list());
 char msg[]="Use on Tool 1?";
 msg[12]+=tool;
 tile(list(),rows[pick].title,0,0,0);
 tile(list(),msg,1,0,0);
 tile(list(),"Cancel",2,show,0);
 check(tile(list(),"Confirm",3,apply,0),1,1);
}
static void choose(P event){
 pick=getdata(target(event));
 if(pick>=64)return;
 clean(list());
 tile(list(),rows[pick].title,0,0,0);
 tile(list(),"Back",1,show,0);
 for(int i=0;i<4;i++){
  char msg[]="Tool 1";
  msg[5]+=i; tile(list(),msg,i+2,confirm,i);
 }
}
static void show(P event){
 (void)event;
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
void restore(P parent){if(tab)check(tab,1,0);clean(parent);}
P install(P parent,P *styles){
 changed=0;
 normal=styles[0];selected=styles[1];font=styles[2];
 tab=tile(parent,"Spoolman",-1,show,0);
 return *(P*)(state+0x250);
}
__asm__(".text\n.global entry\nentry:\nmov x0,x21\nadd x1,sp,#0x78\nb install\n");

