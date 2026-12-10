-- quickplots v0.21.1 statistical and category plotting engine.
-- LuaLaTeX only. In-memory calculation and TeX output: no temp contour files.
local M={}
local function fmt(x)
  if x ~= x or math.abs(x)>1e100 then error('Nonfinite numerical result') end
  return string.format('%.8g',x)
end
local function opt(o,k,d) local v=o and o[k]; return v and v~='' and v or d end
local function truth(x) return x=='true' or x=='yes' or x=='1' end
local function output(s) tex.sprint(s) end
local function nums(line)
  local t={}
  line=line:gsub('[,;\t]',' ')
  for v in line:gmatch('%S+') do
    local n=tonumber(v)
    if n then t[#t+1]=n end
  end
  return t
end
local function load(src)
  local rows={}
  if src:match('^%s*%(') then
    for pair in src:gmatch('%(([^)]*)%)') do local r=nums(pair); if #r>=2 then rows[#rows+1]=r end end
  else
    local f=io.open(src,'r')
    if not f then local found=kpse.find_file(src); if found then f=io.open(found,'r') end end
    assert(f,'quickplots: cannot open data file '..src)
    for line in f:lines() do
      if not line:match('^%s*[#%%]') then
        local r=nums(line); if #r>=2 then rows[#rows+1]=r end
      end
    end
    f:close()
  end
  assert(#rows>=2,'quickplots: expected at least two valid data rows')
  return rows
end
local function xycoords(rows)
  local a={}; for _,r in ipairs(rows) do a[#a+1]='('..fmt(r[1])..','..fmt(r[2])..')' end
  return table.concat(a,' ')
end
local function moments(rows)
  local n=#rows; local mx,my=0,0
  for _,r in ipairs(rows) do mx=mx+r[1];my=my+r[2] end
  mx=mx/n;my=my/n
  local xx,xy,yy=0,0,0
  for _,r in ipairs(rows) do local x=r[1]-mx; local y=r[2]-my; xx=xx+x*x;xy=xy+x*y;yy=yy+y*y end
  return mx,my,xx/(n-1),xy/(n-1),yy/(n-1)
end
local function ellipse(mx,my,xx,xy,yy,s)
  local tr=xx+yy; local delta=math.sqrt(math.max(0,(xx-yy)^2+4*xy^2))
  local l1=math.max(0,(tr+delta)/2);local l2=math.max(0,(tr-delta)/2)
  local a=math.atan(2*xy,xx-yy)/2
  local p={}
  for k=0,100 do local th=2*math.pi*k/100; local dx=s*math.sqrt(l1)*math.cos(th);local dy=s*math.sqrt(l2)*math.sin(th)
    p[#p+1]={mx+dx*math.cos(a)-dy*math.sin(a),my+dx*math.sin(a)+dy*math.cos(a)}
  end
  return p
end
local function pathcoords(path)
  local t={};for _,p in ipairs(path) do t[#t+1]='('..fmt(p[1])..','..fmt(p[2])..')' end
  return table.concat(t,' ')
end
local function parselevels(s)
  local t={};for v in s:gmatch('[-+]?[%d%.]+') do local x=tonumber(v);if x then t[#t+1]=x end end
  return t
end
local function statscatter(src,o)
  local rows=load(src);local mx,my,xx,xy,yy=moments(rows)
  local pcolor=opt(o,'pointcolor','quickplotsMONAITeal')
  local ccolor=opt(o,'contourcolor',pcolor)
  local centercolor=opt(o,'centercolor','quickplotsMONAIAmber')
  local mark=opt(o,'mark','*')
  local size=opt(o,'marksize','1.8pt')
  output('\\addplot+[only marks,mark='..mark..',mark size='..size..',color='..pcolor..',forget plot] coordinates {'..xycoords(rows)..'};')
  if opt(o,'spread','ellipse')=='ellipse' then
    local probs=opt(o,'levels','1,2')
    local probability=opt(o,'levelkind','sigma')=='probability'
    local levels=parselevels(probs)
    local filled=truth(opt(o,'fill','false'))
    -- Draw outer fills before inner fills; every contour outline uses one style.
    if filled then
      for k=#levels,1,-1 do
        local lv=levels[k]; local sig=probability and math.sqrt(-2*math.log(1-lv)) or lv
        local pts=ellipse(mx,my,xx,xy,yy,sig)
        output('\\addplot[draw=none,fill='..ccolor..',fill opacity='..opt(o,'opacity','.12')..',forget plot] coordinates {'..pathcoords(pts)..'} \\closedcycle;')
      end
    end
    for _,lv in ipairs(levels) do
      local sig=probability and math.sqrt(-2*math.log(1-lv)) or lv
      local pts=ellipse(mx,my,xx,xy,yy,sig)
      output('\\addplot[no marks,color='..ccolor..',line width='..opt(o,'width','.8pt')..','..opt(o,'linestyle','solid')..',forget plot] coordinates {'..pathcoords(pts)..'};')
      if truth(opt(o,'labels','false')) then
        local idx=13; local v=pts[idx]
        local lab=probability and fmt(lv*100)..'\\%' or fmt(lv)..'\\sigma'
        output('\\node[fill=white,fill opacity=.92,text opacity=1,inner sep=.9pt,font=\\scriptsize,text='..ccolor..'] at (axis cs:'..fmt(v[1])..','..fmt(v[2])..') {$'..lab..'$};')
      end
    end
  elseif opt(o,'spread','ellipse')=='errorbars' then
    local sx,sy=math.sqrt(math.max(0,xx)),math.sqrt(math.max(0,yy))
    output('\\addplot[no marks,color='..ccolor..',forget plot] coordinates {('..fmt(mx-sx)..','..fmt(my)..') ('..fmt(mx+sx)..','..fmt(my)..')};')
    output('\\addplot[no marks,color='..ccolor..',forget plot] coordinates {('..fmt(mx)..','..fmt(my-sy)..') ('..fmt(mx)..','..fmt(my+sy)..')};')
  end
  if truth(opt(o,'centroid','true')) then
    output('\\addplot[only marks,mark='..mark..',mark size='..size..',color='..centercolor..',forget plot] coordinates {('..fmt(mx)..','..fmt(my)..')};')
  end
end
M.scatter=function(src,o)
  local ok,err=pcall(statscatter,src,o)
  if not ok then tex.error('quickplots statistical scatter failed',{tostring(err)}) end
end
-- Gaussian-kernel 2D density with density-threshold integrated probability.
local function kde(src,o)
  local rows=load(src);local mx,my,xx,xy,yy=moments(rows)
  local nx=math.floor(tonumber(opt(o,'samples','45')) or 45)
  nx=math.max(18,math.min(100,nx))
  local sx=math.sqrt(math.max(xx,1e-14));local sy=math.sqrt(math.max(yy,1e-14))
  local fac=(#rows)^(-1/6)
  local bw=tonumber(opt(o,'bandwidth',''))
  local hx=(bw or sx*fac);local hy=(bw or sy*fac)
  assert(hx>0 and hy>0,'KDE bandwidth must be positive')
  local xmin,xmax,ymin,ymax=math.huge,-math.huge,math.huge,-math.huge
  for _,r in ipairs(rows) do xmin=math.min(xmin,r[1]);xmax=math.max(xmax,r[1]);ymin=math.min(ymin,r[2]);ymax=math.max(ymax,r[2]) end
  xmin=xmin-3*hx;xmax=xmax+3*hx;ymin=ymin-3*hy;ymax=ymax+3*hy
  local dx,dy=(xmax-xmin)/(nx-1),(ymax-ymin)/(nx-1)
  local z,flat={},{}
  for i=1,nx do
    z[i]={};local x=xmin+(i-1)*dx
    for j=1,nx do
      local y=ymin+(j-1)*dy;local acc=0
      for _,r in ipairs(rows) do local a=(x-r[1])/hx;local b=(y-r[2])/hy;acc=acc+math.exp(-.5*(a*a+b*b)) end
      local v=acc/(#rows*2*math.pi*hx*hy)
      z[i][j]=v;flat[#flat+1]=v
    end
  end
  table.sort(flat,function(a,b)return a>b end)
  local mass=0;for _,v in ipairs(flat) do mass=mass+v*dx*dy end
  local levels=parselevels(opt(o,'levels','.5,.8,.95'))
  local thresholds={}
  for _,p in ipairs(levels) do
    assert(p>0 and p<1,'KDE probability levels must lie strictly between 0 and 1')
    local partial=0;local threshold=flat[#flat]
    for _,v in ipairs(flat) do partial=partial+v*dx*dy/mass;threshold=v;if partial>=p then break end end
    thresholds[#thresholds+1]={p=p,z=threshold}
  end
  table.sort(thresholds,function(a,b)return a.z<b.z end) -- outer first
  local function isolines(th)
    local segments={}
    local function triangle(v)
      local hits={}
      for k=1,3 do
        local a,b=v[k],v[k%3+1]
        if (a[3]>=th)~=(b[3]>=th) then
          local f=(th-a[3])/(b[3]-a[3])
          hits[#hits+1]={a[1]+f*(b[1]-a[1]),a[2]+f*(b[2]-a[2])}
        end
      end
      if #hits==2 then segments[#segments+1]=hits end
    end
    for i=1,nx-1 do for j=1,nx-1 do
      local x=xmin+(i-1)*dx;local y=ymin+(j-1)*dy
      local a={x,y,z[i][j]};local b={x+dx,y,z[i+1][j]}
      local c={x+dx,y+dy,z[i+1][j+1]};local d={x,y+dy,z[i][j+1]}
      triangle({a,b,c});triangle({a,c,d})
    end end
    local adj={};local function key(p)return string.format('%.5g:%.5g',p[1]/dx,p[2]/dy)end
    for n,seg in ipairs(segments) do
      for _,p in ipairs(seg) do local k=key(p);adj[k]=adj[k] or {};adj[k][#adj[k]+1]=n end
    end
    local paths,seen={},{}
    for n,seg in ipairs(segments) do if not seen[n] then
      seen[n]=true;local path={seg[1],seg[2]}
      local function extend(front)
        for _=1,#segments do
          local p=front and path[1] or path[#path]
          local old=key(p);local choice=nil
          for _,m in ipairs(adj[old] or {}) do if not seen[m] then choice=m;break end end
          if not choice then break end
          seen[choice]=true
          local s=segments[choice];local q=key(s[1])==old and s[2] or s[1]
          if front then table.insert(path,1,q) else path[#path+1]=q end
        end
      end
      extend(false);extend(true)
      if #path>=3 then paths[#paths+1]=path end
    end end
    return paths
  end
  local c=opt(o,'contourcolor','quickplotsMONAITeal')
  local fill=truth(opt(o,'fill','false'))
  local all={}
  for _,lv in ipairs(thresholds) do all[#all+1]={lv=lv,paths=isolines(lv.z)} end
  if fill then
    for _,d in ipairs(all) do for _,path in ipairs(d.paths) do
      if #path>3 then
        output('\\addplot[draw=none,fill='..c..',fill opacity='..opt(o,'opacity','.10')..',forget plot] coordinates {'..pathcoords(path)..'} \\closedcycle;')
      end
    end end
  end
  for _,d in ipairs(all) do
    local best=nil
    for _,path in ipairs(d.paths) do
      output('\\addplot[no marks,color='..c..',line width='..opt(o,'width','.8pt')..','..opt(o,'linestyle','solid')..',forget plot] coordinates {'..pathcoords(path)..'};')
      if not best or #path>#best then best=path end
    end
    if best and truth(opt(o,'labels','false')) then
      local pt=best[math.floor(#best/4)+1]
      output('\\node[fill=white,inner sep=.8pt,font=\\scriptsize,text='..c..'] at (axis cs:'..fmt(pt[1])..','..fmt(pt[2])..') {'..fmt(100*d.lv.p)..'\\%};')
    end
  end
  if truth(opt(o,'points','true')) then
    output('\\addplot[only marks,mark=*,mark size='..opt(o,'marksize','1.2pt')..',color='..opt(o,'pointcolor','quickplotsMONAISlate')..',opacity=.5,forget plot] coordinates {'..xycoords(rows)..'};')
  end
end
M.kde=function(src,o)
  local ok,err=pcall(kde,src,o)
  if not ok then texio.write_nl('term and log','quickplots KDE Lua error: '..tostring(err)); tex.error('quickplots KDE failed',{tostring(err)}) end
end
local function transpose(rows)
  local runs={};for j=2,#rows[1] do
    local series={};for _,r in ipairs(rows) do if r[j] then series[#series+1]={r[1],r[j]} end end
    if #series>=2 then runs[#runs+1]=series end
  end
  assert(#runs>0,'Expected at least one observation column after x')
  return runs
end
M.ensemble=function(src,o)
  local ok,err=pcall(function()
    local runs=transpose(load(src));local color=opt(o,'color','quickplotsMONAISlate')
    for _,run in ipairs(runs) do
      output('\\addplot[no marks,color='..color..',opacity='..opt(o,'opacity','.08')..',line width='..opt(o,'width','.45pt')..',forget plot] coordinates {'..pathcoords(run)..'};')
    end
  end)
  if not ok then tex.error('quickplots ensemble failed',{tostring(err)}) end
end
local function qtile(arr,p)
  table.sort(arr)
  if p<=0 then return arr[1] end;if p>=1 then return arr[#arr] end
  local k=1+(#arr-1)*p; local a=math.floor(k);local f=k-a
  return arr[a]*(1-f)+arr[math.min(#arr,a+1)]*f
end
M.summary=function(src,o)
  local ok,err=pcall(function()
    local rows=load(src);local mid,lo,hi={},{},{}
    local center=opt(o,'center','median');local unc=opt(o,'uncertainty','quantile')
    local q=parselevels(opt(o,'quantiles','.16,.84'))
    for _,r in ipairs(rows) do
      local vs={};local sum=0
      for j=2,#r do vs[#vs+1]=r[j];sum=sum+r[j] end
      if #vs>0 then
        local m=center=='mean' and sum/#vs or qtile({table.unpack(vs)},.5)
        local lower,upper
        if unc=='std' or unc=='sem' then
          local mu=sum/#vs;local var=0;for _,v in ipairs(vs) do var=var+(v-mu)^2 end
          local sd=math.sqrt(var/math.max(1,#vs-1));if unc=='sem' then sd=sd/math.sqrt(#vs) end
          lower=m-sd;upper=m+sd
        elseif unc=='minmax' then lower=qtile({table.unpack(vs)},0);upper=qtile({table.unpack(vs)},1)
        else lower=qtile({table.unpack(vs)},q[1] or .16);upper=qtile({table.unpack(vs)},q[2] or .84) end
        mid[#mid+1]={r[1],m};lo[#lo+1]={r[1],lower};hi[#hi+1]={r[1],upper}
      end
    end
    assert(#mid>1,'Not enough summary rows')
    local c=opt(o,'color','quickplotsMONAITeal')
    local style=opt(o,'style','band')
    if style=='band' then
      local bands={}
      local b=parselevels(opt(o,'bands',''))
      if #b>=2 and unc=='quantile' then
        for k=1,#b-1,2 do bands[#bands+1]={b[k],b[k+1]} end
      else
        bands={{}}
      end
      for k,pair in ipairs(bands) do
        local lower,upper={},{}
        if pair[1] then
          for _,r in ipairs(rows) do
            local vs={};for j=2,#r do vs[#vs+1]=r[j] end
            if #vs>0 then lower[#lower+1]={r[1],qtile({table.unpack(vs)},pair[1])};upper[#upper+1]={r[1],qtile({table.unpack(vs)},pair[2])} end
          end
        else lower=lo;upper=hi end
        local polygon={};for _,pt in ipairs(upper) do polygon[#polygon+1]=pt end
        for i=#lower,1,-1 do polygon[#polygon+1]=lower[i] end
        local opacity=tonumber(opt(o,'opacity','.18')) * (1+(k-1)*.8)
        output('\\addplot[draw=none,fill='..c..',fill opacity='..fmt(opacity)..',forget plot] coordinates {'..pathcoords(polygon)..'} \\closedcycle;')
      end
    elseif style=='errorbars' then
      for i=1,#mid do
        output('\\addplot[no marks,color='..c..',forget plot] coordinates {'..pathcoords({lo[i],hi[i]})..'};')
      end
    end
    output('\\addplot+[no marks,color='..c..',line width=1.5pt] coordinates {'..pathcoords(mid)..'};')
  end)
  if not ok then tex.error('quickplots summary failed',{tostring(err)}) end
end
M.comb=function(src,o)
  local ok,err=pcall(function()
    local rows=load(src)
    -- Category gridlines are configured by the PGFPlots axis preset;
    -- no artificial horizontal tracks are drawn per observation.
    output('\\addplot+[only marks,mark=*,mark size='..opt(o,'marksize','2.3pt')..',color='..opt(o,'color','quickplotsMONAIAmber')..'] coordinates {'..xycoords(rows)..'};')
  end)
  if not ok then tex.error('quickplots comb failed',{tostring(err)}) end
end
-- Native horizontal bars with optional background tracks and aligned values.
local function categories(src)
  local out={}
  local function add(a,b)
    a=a:match('^%s*(.-)%s*$');b=b:match('^%s*(.-)%s*$')
    local va,vb=tonumber(a),tonumber(b)
    if va then out[#out+1]={v=va,name=b}
    elseif vb then out[#out+1]={v=vb,name=a} end
  end
  if src:match('^%s*%(') then
    for a,b in src:gmatch('%(%s*([^,]+),%s*([^%)]+)%)') do add(a,b) end
  else
    local f=io.open(src,'r')
    if not f then local found=kpse.find_file(src);if found then f=io.open(found,'r') end end
    assert(f,'Cannot open category data '..src)
    for line in f:lines() do
      if line:match('^%s*[^#%%]') then
        local a,b=line:match('^%s*([^,]+),%s*(.-)%s*$')
        if a and b then add(a,b) else
          a,b=line:match('^%s*(%S+)%s+(.+)$')
          if a and b then add(a,b) end
        end
      end
    end
    f:close()
  end
  assert(#out>0,'Need category/value pairs such as (82.2,Germany)')
  return out
end
M.hbar_prepare=function(src)
  local ok,err=pcall(function()
    local rows=categories(src)
    local max=0;for _,r in ipairs(rows) do max=math.max(max,r.v) end
    assert(max>0,'Expected positive horizontal bar values')
    local labels,where={},{}
    for i,r in ipairs(rows) do labels[#labels+1]='{'..r.name..'}';where[#where+1]=tostring(i) end
    tex.sprint('\\expandafter\\gdef\\csname qpp@hbaraxisopts\\endcsname{y dir=reverse,xmin=0,xmax='..fmt(max*1.06)..',clip=false,ytick={'..table.concat(where,',')..'},yticklabels={'..table.concat(labels,',')..'},enlarge y limits=.13}')
  end)
  if not ok then texio.write_nl('term and log','quickplots hbar prepare failed: '..tostring(err));tex.error('quickplots hbar prepare failed',{tostring(err)}) end
end
M.hbar=function(src,o)
  local ok,err=pcall(function()
    local rows=categories(src)
    local max=0; for _,r in ipairs(rows) do max=math.max(max,r.v) end
    assert(max>0,'Positive values are required for category track bars')
    local xmax=tonumber(opt(o,'max','')) or max*1.06
    local valx=max*1.12
    local labels,where,track,bar={},{},{},{}
    for i,r in ipairs(rows) do
      labels[#labels+1]='{'..r.name..'}';where[#where+1]=tostring(i)
      track[#track+1]='('..fmt(max*1.04)..','..i..')'
      bar[#bar+1]='('..fmt(r.v)..','..i..')'
    end
    -- Axis limits and tick settings are prepared *before* opening the axis.
    if truth(opt(o,'track','false')) then
      output('\\addplot[xbar,bar width=9pt,draw=none,fill='..opt(o,'trackcolor','quickplotsMONAIGrid')..',forget plot] coordinates {'..table.concat(track,' ')..'};')
    end
    output('\\addplot[xbar,bar width=7pt,draw=none,fill='..opt(o,'pointcolor','quickplotsMONAITeal')..'] coordinates {'..table.concat(bar,' ')..'};')
    if truth(opt(o,'aligned','false')) then
      for i,r in ipairs(rows) do
        output('\\node[font=\\footnotesize,anchor=west,text=quickplotsMONAIInk,clip=false] at (axis cs:'..fmt(valx)..','..i..') {'..fmt(r.v)..'};')
      end
    end
  end)
  if not ok then texio.write_nl('term and log','quickplots horizontal bar Lua error: '..tostring(err)); tex.error('quickplots horizontal bar failed',{tostring(err)}) end
end
return M
