-- Never ship in Workshop/release. Authorized disposable host only.
local G = GLOBAL
local type, tostring, pcall = G.type, G.tostring, G.pcall
local session, actor, title = GetModConfigData("session"), GetModConfigData("actor"), GetModConfigData("title")
local armed = GetModConfigData("armed") == true
local function log(id, detail)
    G.print("[QPS_AUTO_QA_107] "..id.." "..(detail or ""))
end
local function scope()
    return armed and type(session) == "string" and #session == 16 and session:match("^%x+$") ~= nil
        and type(actor) == "string" and actor ~= "UNSET" and actor ~= ""
        and type(title) == "string" and title:sub(1,8) == "DSTQA - "
        and G.TheNet and G.TheWorld and not G.TheWorld:HasTag("cave")
        and G.TheNet:GetServerIsClientHosted() and G.TheNet:GetServerName() == title
        and G.TheNet:GetSessionIdentifier() == session
end
local function allowed(p)
    return scope() and p and p:IsValid() and p.userid == actor and not p._despawning
        and not p:HasTag("playerghost") and not p:HasTag("corpse")
end
local function valid(e)
    if not e or type(e.IsValid)~="function" then return false end
    local ok,alive=pcall(e.IsValid,e)
    return ok and alive==true
end
local function ready(p)
    if not allowed(p) or p.loadingprotection or p:HasTag("spawnprotection") then return false end
    if G.TheWorld.ismastersim then
        return p.components and p.components.health and p.components.inventory and p.components.builder
            and G.AllPlayers and #G.AllPlayers == 1 and G.AllPlayers[1] == p
    end
    return p == G.ThePlayer and p.components and p.components.playercontroller
        and p.replica and p.replica.inventory and p.replica.builder
end
local function execute(p)
        if G.TheWorld.ismastersim then
            local inv, b, health = p.components.inventory, p.components.builder, p.components.health
            if not G.AllRecipes.homesign then log("SERVER_BLOCKED", "recipe"); return end
            if inv:GetActiveItem() or b:IsBuildBuffered("homesign") then log("SERVER_BLOCKED", "unexpected existing preview"); return end
            for _,item in G.pairs(inv.itemslots) do
                if item.prefab == "minisign_item" then log("SERVER_BLOCKED", "preexisting sign"); return end
            end
            local before = health.invincible == true
            health:SetInvincible(true)
            if health.invincible ~= true then log("SERVER_BLOCKED", "protection"); health:SetInvincible(before); return end
            -- Bounded restore independent of client completion. Do not delete player items.
            p:DoTaskInTime(90, function()
                if valid(p) and p.components and p.components.health == health then
                    if not before and health.invincible then health:SetInvincible(false) end
                    log("SERVER_PROTECTION_RESTORED", tostring(health.invincible == before))
                end
            end)
            local sign = G.SpawnPrefab("minisign_item")
            if not sign then log("SERVER_FAIL", "minisign spawn"); health:SetInvincible(before); return end
            inv:GiveItem(sign)
            b:SetBuildBuffered("homesign", true)
            log("SERVER_PREP", "minisign + homesign buffered; authorized disposable world only")
        end
        if p ~= G.ThePlayer then return end
        local pc = p.components.playercontroller
        local inv = p.replica and p.replica.inventory
        local b = p.replica and p.replica.builder
        local get, status, stats = G.HyperSmooth_GetPlacementGuard, G.HyperSmooth_GetStatus, G.HyperSmooth_GetFrameStats
        local set, skel = G.HyperSmooth_SetPlacementGuard, G.HyperSmooth_SetSkeletal
        if not pc or not inv or not b or type(get) ~= "function" or type(status) ~= "function"
            or type(stats) ~= "function" or type(set) ~= "function" or type(skel) ~= "function"
            or not G.HyperSmooth_Version or G.HyperSmooth_Version() ~= "DST-HyperSmooth/2.5.2-qa" then
            log("CLIENT_BLOCKED", "candidate API/actor"); return
        end
        if not G.KnownModIndex or type(G.KnownModIndex.GetModInfo)~="function" then log("CLIENT_BLOCKED","mod index"); return end
        local info = G.KnownModIndex:GetModInfo("qps-107-qa-issue87")
        if not info or info.version ~= "1.0.7" then log("CLIENT_BLOCKED","candidate alias/version"); return end
        log("RUN_BEGIN","candidate=1.0.7-R5 native=2.5.2-qa forest-only")
        local fps0, skel0 = status()
        local owned_build, owned_active, changed_skel = false, false, false
        local function cleanup()
            if not allowed(p) then return end
            if owned_build then pc:CancelPlacement(); owned_build = false end
            if owned_active then
                local item = inv:GetActiveItem()
                if item and item.prefab == "minisign_item" then inv:ReturnActiveItem() end
                owned_active = false
            end
            if changed_skel then skel(skel0); changed_skel = false end
            set(false)
        end
        local function check(id, ok, detail)
            log(ok and ("PASS "..id) or ("FAIL "..id), detail)
            if not ok then cleanup(); log("RUN_END","FAIL "..id) end
            return ok
        end
        local function measure(id)
            local fps, low, p99, jitter = stats()
            log("METRIC "..id, string.format("avg=%.2f low1=%.2f p99=%.2f jitter=%.2f", fps, low, p99, jitter))
        end
        local function later(sec, f)
            p:DoTaskInTime(sec, function()
                if not allowed(p) or G.ThePlayer ~= p then log("ABORT","actor/session changed"); return end
                local ok, err = G.pcall(f)
                if not ok then log("FAIL EXCEPTION", G.tostring(err)); cleanup() end
            end)
        end
        local function waitfor(id, pred, f, n)
            if pred() then f(); return end
            if n <= 0 then check(id, false, "timeout"); return end
            later(0.1, function() waitfor(id,pred,f,n-1) end)
        end
        local function no_preview()
            return not valid(pc.placer) and not valid(pc.deployplacer) and not valid(pc.terraformer)
        end
        local function status_same(expected)
            local f,s = status()
            return f == fps0 and s == expected
        end
        local function finish()
            if not check("NO_PREVIEW_RESTORE", no_preview() and not get() and status_same(skel0)) then return end
            set(true)
            if not check("LEASE_SET", get() and status_same(skel0)) then return end
            later(0.9, function()
                if not check("LEASE_EXPIRE", not get() and status_same(skel0)) then return end
                cleanup()
                log("RUN_END", "PASS functional cases only; performance acceptance requires A/B comparison")
            end)
        end
        local function recipe_case()
            if not check("RECIPE_BUFFERED", b:IsBuildBuffered("homesign") and no_preview()) then return end
            owned_build = true
            pc:StartBuildPlacementMode(G.AllRecipes.homesign)
            waitfor("BUILD_ENTER", function() return valid(pc.placer) and get() end, function()
                if not check("BUILD_ENTER", status_same(skel0)) then return end
                later(5, function()
                    if not check("BUILD_HELD", valid(pc.placer) and get() and status_same(skel0)) then return end
                    measure("BUILD_HELD")
                    pc:CancelPlacement(); owned_build = false
                    waitfor("BUILD_EXIT", function() return no_preview() and not get() end, function()
                        if not check("BUILD_EXIT", status_same(skel0)) then return end
                        skel(false); changed_skel = true
                        if not check("MANUAL_OFF", status_same(false)) then return end
                        owned_build = true
                        pc:StartBuildPlacementMode(G.AllRecipes.homesign)
                        waitfor("BUILD_MANUAL_OFF", function() return valid(pc.placer) and get() end, function()
                            if not check("BUILD_MANUAL_OFF", status_same(false)) then return end
                            pc:CancelPlacement(); owned_build = false
                            waitfor("MANUAL_OFF_EXIT", function() return no_preview() and not get() end, function()
                                if not check("MANUAL_OFF_EXIT", status_same(false)) then return end
                                skel(skel0); changed_skel = false
                                finish()
                            end,50)
                        end,50)
                    end,50)
                end)
            end,50)
        end
        later(5, function()
            if not check("IDLE", no_preview() and not get() and inv:GetActiveItem()==nil and type(fps0)=="number") then return end
            measure("IDLE")
            local slot
            for k,item in G.pairs(inv:GetItems()) do
                if item.prefab == "minisign_item" then slot=k; break end
            end
            if not check("DEPLOY_ITEM", slot ~= nil) then return end
            owned_active = true
            inv:TakeActiveItemFromAllOfSlot(slot)
            waitfor("DEPLOY_ENTER", function() return valid(pc.deployplacer) and get() end, function()
                if not check("DEPLOY_ENTER", status_same(skel0)) then return end
                later(5, function()
                    if not check("DEPLOY_HELD", valid(pc.deployplacer) and get() and status_same(skel0)) then return end
                    measure("DEPLOY_HELD")
                    inv:ReturnActiveItem(); owned_active = false
                    waitfor("DEPLOY_EXIT", function() return no_preview() and not get() end, function()
                        if not check("DEPLOY_EXIT", status_same(skel0)) then return end
                        recipe_case()
                    end,50)
                end)
            end,50)
        end)
end
AddPlayerPostInit(function(p)
    if not armed then return end
    local attempts, stable = 0, 0
    local function observe()
        if not valid(p) then log("REFUSED","actor removed"); return end
        attempts = attempts + 1
        local ok, is_ready = pcall(ready,p)
        stable = ok and is_ready and stable + 1 or 0
        if stable >= 2 then
            local success, err = pcall(execute,p)
            if not success then log("FAIL EXCEPTION",tostring(err)) end
        elseif attempts >= 60 then
            log("REFUSED","scope/readiness timeout")
        else
            p:DoTaskInTime(0.5, observe)
        end
    end
    p:DoTaskInTime(0.5, observe)
end)
