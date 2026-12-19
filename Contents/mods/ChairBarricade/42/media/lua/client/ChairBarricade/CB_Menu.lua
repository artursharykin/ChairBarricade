require "ChairBarricade/CB_Shared"
require "TimedActions/CB_WedgeChairAction"
require "TimedActions/CB_RemoveChairAction"

-- Right-click menu: wedge a chair under a door, or take a wedged chair back.
local CB = ChairBarricade

local function onWedge(worldobjects, playerNum, door, item)
    local p = getSpecificPlayer(playerNum)
    local x, y, z, edge = CB.placement(door, p)
    local sq = x and getCell():getGridSquare(x, y, z)
    if not sq then return end
    -- stand behind or beside the chair's square on THIS side of the door, never on it
    local spots = CB.standSquares(sq, edge)
    if #spots == 0 then return end
    local here, best, bestD = p:getCurrentSquare(), nil, math.huge
    for _, s in ipairs(spots) do
        if s == here then best = s; bestD = -1; break end
        local d = s:DistToProper(p)
        if d < bestD then best, bestD = s, d end
    end
    ISTimedActionQueue.clear(p)
    if best ~= here then ISTimedActionQueue.add(ISWalkToTimedAction:new(p, best)) end
    ISTimedActionQueue.add(CB_WedgeChairAction:new(p, door, item))
end

local function onRemove(worldobjects, playerNum, chair)
    local p = getSpecificPlayer(playerNum)
    local sq = chair:getSquare()
    if sq and luautils.walkAdj(p, sq, false, { sq }) then
        ISTimedActionQueue.add(CB_RemoveChairAction:new(p, chair))
    end
end

local function blocked(option, why)
    option.notAvailable = true
    local tip = ISWorldObjectContextMenu.addToolTip()
    tip.description = why
    option.toolTip = tip
end

local function onFill(playerNum, context, worldobjects, test)
    if test then return end
    local p = getSpecificPlayer(playerNum)
    if not p or p:getVehicle() then return end

    local door, chair = nil, nil
    for _, o in ipairs(worldobjects) do
        if not door and CB.isDoor(o) then door = o end
        if not chair and o:getName() == CB.OBJ_NAME and CB.data(o) then chair = o end
    end
    if door and not chair then
        local st = CB.doorState(door)
        if st then chair = CB.wedgeOn(getCell():getGridSquare(st.x, st.y, st.z)) end
    end

    if chair then
        local opt = context:addOption(getText("ContextMenu_CB_Remove"), worldobjects, onRemove, playerNum, chair)
        if door then
            local x, y = CB.placement(door, p)
            local sq = chair:getSquare()
            if sq and (x ~= sq:getX() or y ~= sq:getY()) then blocked(opt, getText("Tooltip_CB_OtherSide")) end
        end
        return
    end

    if not door or CB.doorState(door) then return end
    local chairs = CB.chairItems(p)
    if #chairs == 0 then return end

    local label = getText("ContextMenu_CB_Wedge")
    if #chairs == 1 then
        local opt = context:addOption(label, worldobjects, onWedge, playerNum, door, chairs[1])
        local ok, why = CB.canWedge(p, door, chairs[1])
        if not ok then blocked(opt, why) end
    else
        local sub = ISContextMenu:getNew(context)
        context:addSubMenu(context:addOption(label), sub)
        for _, it in ipairs(chairs) do
            local opt = sub:addOption(it:getDisplayName(), worldobjects, onWedge, playerNum, door, it)
            local ok, why = CB.canWedge(p, door, it)
            if not ok then blocked(opt, why) end
        end
    end
end

Events.OnFillWorldObjectContextMenu.Add(onFill)
Events.OnGameStart.Add(function()
    local n = 0
    for _ in pairs(CB.CHAIRS) do n = n + 1 end
    CB.log("loaded:", #CB.GROUPS, "chair types,", n, "chair sprites, tilted tile ok:", tostring(getSprite("chairbarricade_tilted_01_0") ~= nil),
           "door hp multiplier", CB.multiplier())
end)
