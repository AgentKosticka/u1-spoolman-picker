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
typedef unsigned I;
struct card {
 I id,flags,percent,n,rgb[8];
 char title[16],vendor[12],number[12],grams[12],badge[8];
};
struct header { I revision,offline,pages,total; char info[3][32]; };
struct page { I prev,next,filter,count; char material[24],number[12];struct card cards[4]; };
_Static_assert(sizeof(struct page)==484 && sizeof(struct header)==112,"catalogue ABI");
extern P timer_create_ui(void (*callback)(P),unsigned,P);
extern void timer_delete_ui(P),close_details(void),remove_flag(P,int);
extern int hidden(P,int);
extern long seek_file(int,long,int);
extern P small_font;
static P timer,editor;
static I tool,ticks,page_no,busy,diagnostics,settle;
static struct header head;
static struct page page;
static void action(P);
static void show(P);
static void redraw(void);
static void cancel_wait(void){
 if(timer)timer_delete_ui(timer);
 timer=0;busy=0;
}
static void failure(const char *msg){
 cancel_wait();
 clean(list());
 tile(list(),msg,0,0,0);
 tile(list(),"Back",1,show,0);
}
static int equals(const char *a,const char *b){
 while(*a && *a==*b){a++;b++;}
 return *a==*b;
}
static P box(P parent,int x,int y,int w,int h,int r){
 P b=button(parent);
 reset(b);style(b,normal,0);style(b,selected,1);
 radius(b,r,0);radius(b,r,1);
 size(b,w,h);align(b,0,x,y);
 return b;
}
static void block(P parent,int x,int y,int w,int h,int r,I rgb){
 P b=box(parent,x,y,w,h,r);
 remove_flag(b,2); // LV_OBJ_FLAG_CLICKABLE
 bg(b,rgb,0);
}
static void caption(P parent,const char *s,int x,int y,I rgb){
 P l=label(parent);text(l,s);style(l,small_font,0);color(l,rgb,0);
 if(x==-1)center(l);else if(x<0)align(l,3,x,y);else align(l,0,x,y);
}
enum {PREV=4,NEXT,FILTER,INFO,RETURN};
static void control(const char *s,int x,int y,int w,int id,int enabled){
 P b=box(list(),x,y,w,38,12);
 caption(b,s,-1,0,enabled?0xffffff:diagnostics?0xd4d7dc:0x878b92);
 if(enabled){setdata(b,id);listen(b,action,7,0);}
}
static void draw_card(int index){
 struct card *c=page.cards+index;
 P b=box(list(),174*(index%2),45+86*(index/2),166,80,14);
 setdata(b,index);listen(b,action,7,0);
 if(c->flags&1)check(b,1,1);
 I fg=c->flags&2?0xb6bac1:0xffffff;
 I secondary=c->flags&1?0xe0eaff:0xb6bac1;
 int n=c->n;
 if(n<1||n>8)n=1;
 if(n==1){
  block(b,10,12,30,30,15,c->rgb[0]);
 }else{
  // Vertical slices of a 30px disc. Mirror the edges about the centre.
  static const unsigned char inset[15]={11,8,7,5,4,3,2,2,1,1,1,0,0,0,0};
  for(int x=0;x<30;){
   int edge=inset[x<15?x:29-x],stripe=x*n/30,end=x+1;
   while(end<30 && inset[end<15?end:29-end]==edge && end*n/30==stripe)end++;
   block(b,10+x,12+edge,end-x,30-2*edge,0,c->rgb[stripe]);
   x=end;
  }
 }
 caption(b,c->title,48,7,fg);
 caption(b,c->vendor,48,27,secondary);
 if(c->badge[0] && !(c->flags&1))caption(b,c->badge,67,47,fg);
 caption(b,c->number,-10,47,secondary);
 caption(b,c->grams,10,47,c->flags&4?0xffbe66:fg);
 block(b,10,69,146,4,2,0x535960);
 if(c->percent && c->percent<=100)
  block(b,10,69,2+144*c->percent/100,4,2,c->flags&4?0xff9933:c->flags&1?0xffffff:0x62d9bc);
}
static int read_page(int changed_only){
 char file[]=DIR "view2-0";
 file[sizeof(file)-2]+=tool;
 int f=openfile(file,0);
 if(f<0)return -1;
 struct header h;
 int got=readfile(f,&h,sizeof h);
 if(got!=sizeof h||!h.pages){closefile(f);return -1;}
 if(changed_only && h.revision==head.revision && h.offline==head.offline){
  closefile(f);return 0;
 }
 if(page_no>=h.pages)page_no=0;
 long offset=sizeof h+(U)page_no*sizeof page;
 if(seek_file(f,offset,0)!=offset){closefile(f);return -1;}
 got=readfile(f,&page,sizeof page);
 closefile(f);
 if(got!=sizeof page || page.count>4)return -1;
 head=h;
 return 1;
}
static void redraw(void){
 clean(list());
 settle=2;
 if(diagnostics){
  for(int i=0;i<3;i++)control(head.info[i],0,i*45,340,0,0);
  control("U1 2.2.0  |  Picker 0.2.0",0,135,340,0,0);
  control("Back",0,210,340,RETURN,1);
  return;
 }
 control(page.material,0,0,248,FILTER,1);
 control(head.offline?"Offline":"Info",257,0,83,INFO,1);
 for(I i=0;i<page.count;i++)draw_card(i);
 if(!page.count)control(head.offline?"Offline | No cache":"No rolls",0,110,340,INFO,1);
 control("Prev",0,221,94,PREV,page.prev!=page_no);
 caption(list(),page.number,149,230,0xb6bac1);
 control("Next",246,221,94,NEXT,page.next!=page_no);
}
static void poll_result(P current){
 if(current!=timer)return;
 if(editor!=*(P*)(state+0x250)||!editor||tool!=(unsigned char)state[0x10]){
  cancel_wait();return;
 }
 if(settle)settle--;
 if(!busy){
  if(++ticks%10==0 && read_page(1)>0)redraw();
  return;
 }
 int pending=openfile(DIR "request",0);
 if(pending>=0){
  closefile(pending);
  if(++ticks<400)return;
  failure("Timed out");return;
 }
 cancel_wait();
 char msg[64]={0};
 int f=openfile(DIR "status",0);
 int n=f<0?0:readfile(f,msg,63);
 if(f>=0)closefile(f);
 if(n>0 && (equals(msg,"Assigned")||equals(msg,"Already set"))){
  close_details();return;
 }
 failure(n>0?msg:"Unavailable");
}
int on_back(P p,int flag){
 if(p==*(P*)(state+0x238)){
  if(busy)return 1;
  cancel_wait();
 }
 return hidden(p,flag);
}
static void action(P event){
 U index=getdata(target(event));
 if(busy||settle||!timer)return;
 if(index>=4){
  if(index==INFO)diagnostics=1;
  if(index==RETURN)diagnostics=0;
  if(index==NEXT)page_no=page.next;
  if(index==PREV)page_no=page.prev;
  if(index==FILTER)page_no=page.filter;
  if(read_page(0)<0){failure("Unavailable");return;}
  redraw();return;
 }
 if(index>=page.count || tool>=4 || tool!=(unsigned char)state[0x10])return;
 if(head.offline){failure("Offline");return;}
 if(page.cards[index].flags&2){failure("Already in use");return;}
 unsigned req[2]={tool,page.cards[index].id};
 if(read_page(1)!=0){redraw();return;}
 int f=openfile(DIR "request",1|64|128,0600);
 int n=f<0?0:writefile(f,req,8);
 if(f>=0)closefile(f);
 if(n!=8){failure("Busy");return;}
 busy=1;ticks=0;
 clean(list());tile(list(),"Assigning...",0,0,0);
}
static void show(P event){
 (void)event;
 if(busy)return;
 cancel_wait();
 tool=(unsigned char)state[0x10];
 editor=*(P*)(state+0x250);
 if(tool>=4||!editor)return;
 for(int i=0;i<3;i++)check(((P*)(state+0x60))[i],1,0);
 check(tab,1,1);
 for(int i=0;i<27;i++)((P*)(state+0x80))[i]=0;
 page_no=diagnostics=ticks=0;
 if(read_page(0)<0){failure("Unavailable");return;}
 redraw();
 timer=timer_create_ui(poll_result,100,0);
}
void restore(P parent){cancel_wait();if(tab)check(tab,1,0);clean(parent);}
P install(P parent,P *styles){
 cancel_wait();
 normal=styles[0];selected=styles[1];font=styles[2];
 tab=tile(parent,"Spoolman",-1,show,0);
 return *(P*)(state+0x250);
}
__asm__(".text\n.global entry\nentry:\nmov x0,x21\nadd x1,sp,#0x78\nb install\n");
