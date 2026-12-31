#include "../src/native/zedy_audio.cpp"
#include <iostream>
#include <cassert>
int main(int argc,char** argv){
    assert(argc==2);
    auto p=zk_new(),q=zk_new();
    float x[256],y[256],l[256],r[256];
    for(auto e:{p,q}){
        assert(zk_font(e,argv[1])==0);
        for(int i=0;i<256;i++)zk_on(e,i/88,21+i%88,127);
        for(int i=0;i<20;i++)zk_render(e,256,l,r);
    }
    zk_on(p,6,60,127);
    zk_render(p,256,x,y);zk_render(q,256,l,r);
    float residual=0;
    for(int i=0;i<97;i++)residual=std::max({residual,std::abs(x[i]-l[i]),std::abs(y[i]-r[i])});
    std::cout<<"Steal first sample and lookahead difference "<<residual<<std::endl;
    assert(residual<.00001f);
    zk_delete(p);zk_delete(q);
}
