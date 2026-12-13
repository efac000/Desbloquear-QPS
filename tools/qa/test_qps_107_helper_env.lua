-- Lua 5.1, no __index=_G in the mod environment. Tests actual delayed helper callbacks.
local path = "tools/qa/fixtures/qps-placement-auto-qa/modmain.lua"
local function scenario(opts)
    local now, tasks, logs = 0, {}, {}
    local G = {type=type,tostring=tostring,pcall=pcall,pairs=pairs}
    G.print=function(s) logs[#logs+1]=s end
    local cfg={armed=true,session="1111111111111111",actor="QA_ACTOR",title="DSTQA - QPS107"}
    if opts.disabled then cfg.armed=false end
    local p={userid="QA_ACTOR",loadingprotection=opts.loading,components={},replica={}}
    p.IsValid=function() return not opts.removed end
    p.HasTag=function(_,tag) return opts.ghost and tag=="playerghost" end
    p.DoTaskInTime=function(_,dt,f) tasks[#tasks+1]={t=now+dt,f=f} end
    G.TheWorld={ismastersim=opts.server==true,HasTag=function(_,tag) return opts.cave and tag=="cave" end}
    G.TheNet={GetServerName=function()return opts.wrongtitle and "Personal" or cfg.title end,
       GetSessionIdentifier=function()return opts.wrongsession and "2222222222222222" or cfg.session end,
       GetServerIsClientHosted=function()return not opts.dedicated end}
    G.AllPlayers=opts.extra and {p,{}} or {p}
    local inv={itemslots={}}
    local item={prefab="minisign_item"}
    local buffered=false
    local health={invincible=opts.before==true}
    health.SetInvincible=function(_,v)health.invincible=v end
    inv.GetActiveItem=function()return nil end
    inv.GiveItem=function(_,v)inv.itemslots[1]=v end
    local b={IsBuildBuffered=function()return buffered end,SetBuildBuffered=function(_,_,v)buffered=v end}
    G.AllRecipes={homesign={}}
    G.SpawnPrefab=function(n)assert(n=="minisign_item");return item end
    p.components={health=health,inventory=inv,builder=b,playercontroller={}}
    p.replica={inventory=inv,builder=b}
    if not opts.server then G.ThePlayer=p end
    local env={GLOBAL=G,type=type,tostring=tostring,math=math,table=table,string=string,ipairs=ipairs,pairs=pairs,print=print,
       GetModConfigData=function(k)return cfg[k]end,AddPlayerPostInit=function(f)f(p)end}
    assert(env.assert==nil and env.pcall==nil and getmetatable(env)==nil)
    setfenv(assert(loadfile(path)),env)()
    local function advance(max)
        for i=1,1000 do
            table.sort(tasks,function(a,b)return a.t<b.t end)
            if #tasks==0 or tasks[1].t>max then break end
            local task=table.remove(tasks,1);now=task.t
            task.f()
        end
    end
    local function has(pattern)
        for _,s in ipairs(logs)do if s:find(pattern,1,true)then return true end end
        return false
    end
    return {p=p,inv=inv,health=health,advance=advance,has=has}
end
for _,opts in ipairs({{disabled=true},{wrongtitle=true},{wrongsession=true},{dedicated=true},{cave=true},{ghost=true},{removed=true},{extra=true}})do
    opts.server=true
    local s=scenario(opts);s.advance(100)
    assert(next(s.inv.itemslots)==nil and not s.health.invincible and not s.has("SERVER_PREP"))
end
local s=scenario({server=true,loading=true})
s.advance(1);assert(not s.has("SERVER_PREP"))
s.p.loadingprotection=nil
s.advance(1.5);assert(not s.has("SERVER_PREP"))
s.advance(2);assert(s.has("SERVER_PREP") and s.health.invincible and s.inv.itemslots[1].prefab=="minisign_item")
s.advance(100);assert(not s.health.invincible and s.has("SERVER_PROTECTION_RESTORED true"))
local t=scenario({server=true,loading=true});t.advance(31);assert(t.has("scope/readiness timeout") and not t.has("SERVER_PREP"))
local u=scenario({});u.advance(5);assert(u.has("CLIENT_BLOCKED") and not u.has("RUN_BEGIN"))
local saved=scenario({server=true,before=true});saved.advance(100)
assert(saved.has("SERVER_PREP") and saved.health.invincible)
local changed=scenario({server=true});changed.advance(2)
changed.p._despawning=true;changed.advance(100)
assert(changed.has("SERVER_PROTECTION_RESTORED true") and not changed.health.invincible)
print("PASS QA_MOD_ENV_SCOPE_8_READINESS_2_TIMEOUT_PROTECTION_CLIENT_API")
