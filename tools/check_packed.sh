#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
font=${1:-/usr/share/sounds/sf2/TimGM6mb.sf2}
for mode in scalar packed; do
    flags=()
    if [ "$mode" = scalar ]; then flags+=(-DZK_SCALAR); fi
    g++ -O3 -std=c++17 -pthread "${flags[@]}" -Isrc/native -x c++ - -ldl -o "$tmp/$mode" <<'CPP'
#include "zedy_audio.cpp"
#include <cassert>
#include <random>
int main(int argc,char** argv){
    assert(argc==2);
    Engine e;
    assert(zk_font(&e,argv[1])==0);
    std::mt19937 rng(4381);
    float samples[1024];
    for(int frames:{128,256,512}){
        for(int channel:{16,17})zk_cc(&e,channel,64,127);
        for(int i=0;i<128;++i)zk_on(&e,16+i/88,21+i%88,127);
        for(int j=0;j<320;++j){
            if(j==6)for(int i=0;i<128;++i)zk_off(&e,16+i/88,21+i%88);
            if(j==100)for(int channel:{16,17})zk_cc(&e,channel,64,0);
            if(j>130&&j<230){
                int k=21+rng()%88;
                zk_event_at(&e,e.cursor+7,0,16,k,64+rng()%64);
                zk_event_at(&e,e.cursor+frames-8,1,16,k,0);
            }
            e.output(samples,frames);
            if(std::fwrite(samples,sizeof(float),2*frames,stdout)!=size_t(2*frames))return 1;
        }
    }
}
CPP
    "$tmp/$mode" "$font" > "$tmp/$mode.raw"
done
cmp "$tmp/scalar.raw" "$tmp/packed.raw"
echo 'PASS identical float32 stereo samples'
