#include <libvisio/libvisio.h>
#include <librevenge/librevenge.h>
#include <librevenge-stream/librevenge-stream.h>
#include <cstdio>
#include <string>
int main(int c,char**v){
  librevenge::RVNGFileStream in(v[1]);
  librevenge::RVNGStringVector out;
  librevenge::RVNGSVGDrawingGenerator g(out,"svg");
  bool ok = (c>3) ? libvisio::VisioDocument::parse(&in,&g) : libvisio::VisioDocument::parseStencils(&in,&g);
  if(!ok){fprintf(stderr,"fail\n");return 1;}
  for(unsigned i=0;i<out.size();i++){
    std::string fn=std::string(v[2])+"_"+std::to_string(i)+".svg";
    FILE*f=fopen(fn.c_str(),"w");
    fputs("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n",f);
    fputs(out[i].cstr(),f);fclose(f);}
  printf("%u\n",out.size());}
