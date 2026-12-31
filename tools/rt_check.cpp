#include "../src/native/zedy_audio.cpp"
#include <cassert>
#include <iostream>
int main(int argc,char** argv){
 assert(argc==2);
 auto p=zk_new();assert(zk_font(p,argv[1])==0);
 auto ref=zk_new();assert(zk_font(ref,argv[1])==0);
 zk_wet(ref,0);
 float l[256]{},r[256]{},st[5];
 zk_wet(p,0);
 zk_event_at(p,137,0,0,60,127);zk_render(p,256,l,r);
 for(int i=0;i<137;i++)assert(l[i]==0&&r[i]==0);
 zk_stats(p,st);assert(st[4]>0);
 float x[256],y[256];
 zk_render(ref,137,x,y);zk_on(ref,0,60,127);zk_render(ref,119,x+137,y+137);
 for(int i=0;i<256;i++)assert(l[i]==x[i]&&r[i]==y[i]);
 zk_render(ref,256,x,y);zk_render(p,256,l,r);
 for(int i=0;i<256;i++)assert(l[i]==x[i]&&r[i]==y[i]);
 zk_delete(ref);
 std::atomic<bool> done{false};
 std::thread consumer([&]{
    for(int i=0;i<1200;i++){
        zk_render(p,256,l,r);
        for(int k=0;k<256;k++)assert(std::isfinite(l[k])&&std::isfinite(r[k])&&std::abs(l[k])<=.891251f&&std::abs(r[k])<=.891251f);
    }
    done=true;
 });
 for(int j=0;j<800&&!done;j++){
    zk_on(p,1,21+j%88,127);zk_cc(p,1,64,(j%8)?127:0);zk_off(p,1,21+j%88);
    zk_config(p,90,1,0,j%8,2,1,1,0);zk_stats(p,st);
    std::this_thread::sleep_for(std::chrono::microseconds(80));
 }
 consumer.join();zk_delete(p);std::cout<<"concurrent render passed\n";
}
