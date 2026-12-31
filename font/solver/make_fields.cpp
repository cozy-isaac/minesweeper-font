// Make minefields that never need a guess: ./make_fields 1716 > ../fields.txt
// For the big board, compile with -DSIZE=16 -DBOMBS=40.
// Each line is the square that starts open, then the field, row by row: * is a mine, a digit is the number of mines around.
#include <bits/stdc++.h>
using namespace std;
#ifndef SIZE
#define SIZE 9
#define BOMBS 10
#endif
const int W=SIZE,N=W*W,MINES=BOMBS; static vector<int> near_[N];
struct Field{int v[N];};
static void open(const Field&f,vector<char>&o,int p){vector<int>q{p};o[p]=1;while(q.size()){int x=q.back();q.pop_back();if(f.v[x]==0)for(int y:near_[x])if(!o[y])o[y]=1,q.push_back(y);}}
// Solve as a person would: from one number at a time, then from two numbers that share squares. Returns the digs needed, or -1.
static int solve(const Field&f,int start,int&hard){vector<char>o(N,0),m(N,0);open(f,o,start);int digs=0;hard=0;
  for(;;){vector<pair<set<int>,int>>c;for(int p=0;p<N;p++)if(o[p]&&f.v[p]>0){set<int>s;int k=f.v[p];for(int q:near_[p])if(m[q])k--;else if(!o[q])s.insert(q);if(s.size())c.push_back({s,k});}
    bool moved=false;auto safe=[&](int p){if(!o[p])open(f,o,p),digs++,moved=true;};auto mine=[&](int p){if(!m[p])m[p]=1,moved=true;};
    for(auto&[s,k]:c){if(k==0)for(int p:s)safe(p);else if(k==(int)s.size())for(int p:s)mine(p);if(moved)break;}
    if(!moved)for(auto&[a,j]:c){for(auto&[b,k]:c){vector<int>x,y;set_difference(a.begin(),a.end(),b.begin(),b.end(),back_inserter(x));set_difference(b.begin(),b.end(),a.begin(),a.end(),back_inserter(y));
      if(x.size()&&j-k==(int)x.size()){for(int p:x)mine(p);for(int p:y)safe(p);}if(moved)break;}if(moved){hard++;break;}}
    if(!moved)break;}
  for(int p=0;p<N;p++)if(f.v[p]>=0&&!o[p])return -1;return digs;}
int main(int c,char**v){int want=atoi(v[1]);mt19937 R(2026);for(int p=0;p<N;p++)for(int y=-1;y<2;y++)for(int x=-1;x<2;x++){int r=p/W+y,k=p%W+x;if((x||y)&&r>=0&&r<W&&k>=0&&k<W)near_[p].push_back(r*W+k);}
  set<string>seen;long tries=0,td=0,th=0;while((int)seen.size()<want){tries++;Field f;fill(f.v,f.v+N,0);vector<int>s(N);iota(s.begin(),s.end(),0);shuffle(s.begin(),s.end(),R);for(int i=0;i<MINES;i++)f.v[s[i]]=-1;
    vector<int>zero;for(int p=0;p<N;p++)if(f.v[p]==0){for(int q:near_[p])f.v[p]+=f.v[q]<0;if(!f.v[p])zero.push_back(p);}if(zero.empty())continue;int st=zero[R()%zero.size()],hard,d=solve(f,st,hard);
    if(d<12||hard<1)continue; // skip fields that open by themselves or need no thought
    string l;for(int p=0;p<N;p++)l+=f.v[p]<0?'*':char('0'+f.v[p]);if(!seen.insert(l).second)continue;printf("%d %s\n",st,l.c_str());td+=d;th+=hard;}
  fprintf(stderr,"%d fields from %ld tries; on average %.1f digs and %.1f steps that compare two numbers\n",want,tries,1.*td/want,1.*th/want);}
