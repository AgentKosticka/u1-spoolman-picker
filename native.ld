SECTIONS {
 . = 0x2800000;
 .picker : { *(.text*) *(.rodata*) }
 .bss 0x271fa00 (NOLOAD) : { *(.bss*) }
 /DISCARD/ : { *(.eh_frame*) *(.comment*) *(.note*) }
}
state = 0x268bf00;
button = 0x9be30;
reset = 0x65c00;
style = 0x65d60;
radius = 0x62ef0;
size = 0x5bfd0;
align = 0x5c4c0;
label = 0xb7520;
text = 0xb8d90;
center = 0x60060;
color = 0x62e00;
theme = 0x4d030;
setdata = 0x62410;
getdata = 0x62420;
target = 0x511f0;
listen = 0x59dc0;
check = 0x611d0;
clean = 0x54600;
openfile = 0xe6a0;
readfile = 0xe8d0;
closefile = 0xedb0;
writefile = 0xee20;

bg = 0x62810;
live_colors = 0x16d1d0;
overview = 0x2686d10;
details = 0x12b8e0;
hidden = 0x611f0;

timer_create_ui = 0x4d5d0;
timer_delete_ui = 0x4d710;
close_details = 0x12b890;
small_font = 0x64d3d8;
seek_file = 0xf0a0;
remove_flag = 0x60940;
memcpy = 0xe4c0;
memset = 0xe790;
