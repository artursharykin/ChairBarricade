-- ChairBarricade shared logic. Loaded on clients and the server.
-- State lives only in modData as plain values (never live Java objects), so saves and MP sync stay safe.
--   door modData[CB.KEY]  = { x, y, z (chair square), chair, mult, h0, h1, max0, wasLocked, hadCustomLock }
--   chair modData[CB.KEY] = { chair (original sprite), cond, dx, dy, dz (door square), edge }
require "ChairBarricade/CB_ChairData"

ChairBarricade = ChairBarricade or {}
local CB = ChairBarricade

CB.TAG = "[ChairBarricade]"
CB.KEY = "ChairBarricade"
CB.OBJ_NAME = "ChairBarricadeChair"
local OPPOSITE = { N = "S", S = "N", E = "W", W = "E" }

function CB.log(...)
    local t = { CB.TAG }
    for i = 1, select("#", ...) do t[#t + 1] = tostring(select(i, ...)) end
    print(table.concat(t, " "))
end

function CB.multiplier()
    local sv = SandboxVars and SandboxVars.ChairBarricade
    local m = sv and tonumber(sv.DoorHealthMultiplier) or 5
    if m < 1 then m = 1 end
    return m
end

-- Doors ------------------------------------------------------------------

function CB.isDoor(o)
    if not o then return false end
    if instanceof(o, "IsoDoor") then return true end
    return instanceof(o, "IsoThumpable") and o:isDoor()
end

-- Big garage doors (and truck doors) are never wedgeable: every such tile carries the GarageDoor property.
function CB.isGarageDoor(door)
    local props = door:getProperties()
    if props and props:has("GarageDoor") then return true end
    return instanceof(door, "IsoDoor") and IsoDoor.getGarageDoorIndex(door) ~= -1
end

-- Read our modData without creating an empty table on every object we look at (those get saved).
function CB.data(o)
    if o and o:hasModData() then return o:getModData()[CB.KEY] end
    return nil
end

function CB.doorState(door)
    return CB.data(door)
end

function CB.findDoorAt(x, y, z)
    local sq = getCell():getGridSquare(x, y, z)
    if not sq then return nil end
    local objs = sq:getObjects()
    for i = 0, objs:size() - 1 do
        local o = objs:get(i)
        if CB.isDoor(o) and CB.doorState(o) then return o end
    end
    return nil
end

-- Which square gets the chair, and which edge of that square the door is on,
-- for a character standing on one side of the door.
function CB.placement(door, character)
    local sq = door:getSquare()
    if not sq then return nil end
    local x, y, z = sq:getX(), sq:getY(), sq:getZ()
    if door:getNorth() then
        if character:getY() >= y then return x, y, z, "N" end
        return x, y - 1, z, "S"
    end
    if character:getX() >= x then return x, y, z, "W" end
    return x - 1, y, z, "E"
end

-- True if this door (or its double-door partner) is held shut by a chair that is still there.
function CB.isWedged(door)
    if not CB.isDoor(door) then return false end
    local doors = { door }
    if buildUtil and buildUtil.getDoubleDoorObjects then
        for _, o in ipairs(buildUtil.getDoubleDoorObjects(door)) do doors[#doors + 1] = o end
    end
    for _, d in ipairs(doors) do
        local st = CB.doorState(d)
        if st and CB.wedgeOn(getCell():getGridSquare(st.x, st.y, st.z)) then return true end
    end
    return false
end

-- Squares the player can stand on to wedge from their side: behind and beside the chair's square,
-- never across the door (vanilla's finder treats an open door as passable).
local BEHIND = { N = { 0, 1 }, S = { 0, -1 }, W = { 1, 0 }, E = { -1, 0 } }
function CB.standSquares(chairSq, edge)
    local x, y, z = chairSq:getX(), chairSq:getY(), chairSq:getZ()
    local bx, by = BEHIND[edge][1], BEHIND[edge][2]
    local sx, sy = by ~= 0 and 1 or 0, bx ~= 0 and 1 or 0       -- sideways axis
    local cand = { { bx, by }, { bx + sx, by + sy }, { bx - sx, by - sy }, { sx, sy }, { -sx, -sy } }
    local out = {}
    for _, d in ipairs(cand) do
        local sq = getCell():getGridSquare(x + d[1], y + d[2], z)
        if sq and sq:isFree(false) and AdjacentFreeTileFinder.privTrySquareForWalls(chairSq, sq) then out[#out + 1] = sq end
    end
    return out
end

-- Chairs -----------------------------------------------------------------

function CB.chairSpriteOf(item)
    if not item or not instanceof(item, "Moveable") then return nil end
    local s = item:getWorldSprite()
    if s and CB.CHAIRS[s] then return s end
    return nil
end

function CB.chairItems(character)
    local out = {}
    local items = character:getInventory():getItems()
    for i = 0, items:size() - 1 do
        local it = items:get(i)
        if CB.chairSpriteOf(it) then out[#out + 1] = it end
    end
    return out
end

-- Sprite to show for a chair wedged against a door on `edge` of its square.
-- Tilted variant if the pipeline has rendered one, else the same chair facing away from the door.
function CB.wedgeSprite(chairSprite, edge)
    local g = CB.GROUPS[CB.CHAIRS[chairSprite]]
    if g then
        if g.tilt and g.tilt[edge] then return g.tilt[edge] end
        if g.face[OPPOSITE[edge]] then return g.face[OPPOSITE[edge]] end
    end
    return chairSprite
end

function CB.wedgeOn(sq)
    if not sq then return nil end
    local objs = sq:getObjects()
    for i = 0, objs:size() - 1 do
        local o = objs:get(i)
        if o and o:getName() == CB.OBJ_NAME and CB.data(o) then return o end
    end
    return nil
end

local function othersOn(sq, character)
    local movers = sq:getMovingObjects()
    for i = 0, movers:size() - 1 do
        if movers:get(i) ~= character then return true end
    end
    return false
end

-- Validation (client menu and server isValid use the same checks) -----------

function CB.canWedge(character, door, item)
    if not CB.isDoor(door) or door:getObjectIndex() == -1 then return false, "Not a door" end
    if CB.isGarageDoor(door) then return false, "Garage doors can't be wedged" end
    if CB.doorState(door) then return false, "Already wedged" end
    if not CB.chairSpriteOf(item) or item:getContainer() ~= character:getInventory() then return false, "No chair in inventory" end
    local x, y, z, edge = CB.placement(door, character)
    if not x then return false, "No room for the chair" end
    local sq = getCell():getGridSquare(x, y, z)
    if not sq then return false, "No room for the chair" end
    if CB.wedgeOn(sq) then return false, "A chair is already there" end
    if sq:isSolid() or sq:isSolidTrans() then return false, "Something is in the way" end
    if othersOn(sq, character) then return false, "Someone is standing there" end
    return true, nil, sq, edge
end

function CB.canRemove(character, chair)
    if not chair or chair:getObjectIndex() == -1 or not CB.data(chair) then return false, "Nothing to remove" end
    local sq, here = chair:getSquare(), character:getCurrentSquare()
    if not sq or not here or sq:getZ() ~= here:getZ() then return false, "Too far" end
    if math.abs(sq:getX() - here:getX()) > 1 or math.abs(sq:getY() - here:getY()) > 1 then return false, "Too far" end
    if here ~= sq and not here:canReachTo(sq) then return false, "Can't reach it from this side" end
    return true
end

-- Server-side effects (run from timed action complete(); in SP this is local) ---

local function setLocked(door, locked)
    door:setLockedByKey(locked)
    door:syncIsoObject(false, 0, nil, nil)
    for _, o in ipairs(buildUtil.getDoubleDoorObjects(door)) do
        if o ~= door then
            o:setLockedByKey(locked)
            o:syncIsoObject(false, 0, nil, nil)
        end
    end
end

function CB.applyWedge(character, door, item)
    local ok, why, sq, edge = CB.canWedge(character, door, item)
    if not ok then CB.log("wedge refused:", why); return false end
    if door:IsOpen() then CB.log("wedge refused: door is open"); return false end

    local chairSprite = CB.chairSpriteOf(item)
    local spriteName = CB.wedgeSprite(chairSprite, edge)
    local dsq = door:getSquare()

    local inv = character:getInventory()
    local cond = item:getCondition()
    if character:isEquipped(item) then character:removeFromHands(item) end
    inv:Remove(item)
    sendRemoveItemFromContainer(inv, item)

    local obj = IsoObject.new(sq, spriteName, CB.OBJ_NAME)
    obj:getModData()[CB.KEY] = { chair = chairSprite, cond = cond, dx = dsq:getX(), dy = dsq:getY(), dz = dsq:getZ(), edge = edge }
    sq:AddTileObject(obj)
    obj:transmitCompleteItemToClients()

    local md = door:getModData()
    local mult = CB.multiplier()
    local st = { x = sq:getX(), y = sq:getY(), z = sq:getZ(), chair = chairSprite, mult = mult,
                 h0 = door:getHealth(), max0 = door:getMaxHealth(),
                 wasLocked = door:isLockedByKey() and true or false, hadCustomLock = md.CustomLock and true or false }
    if instanceof(door, "IsoThumpable") then door:setMaxHealth(math.floor(st.max0 * mult)) end
    door:setHealth(math.floor(st.h0 * mult))
    st.h1 = door:getHealth()                     -- health right after wedging
    setLocked(door, true)
    md[CB.KEY] = st
    md.CustomLock = true
    door:transmitModData()

    CB.log("wedged", chairSprite, "as", spriteName, "edge", edge, "door hp", st.h0, "->", door:getHealth(),
           "max", st.max0, "x" .. mult, "locked", tostring(door:isLockedByKey()))
    return true
end

-- Give the door back its health, lock state and CustomLock. Safe to call twice.
function CB.releaseDoor(cst)
    local door = cst and CB.findDoorAt(cst.dx, cst.dy, cst.dz)
    if not door then return nil end
    local md = door:getModData()
    local st = md[CB.KEY]
    -- undamaged since wedging: exact old health back; damaged: scale down. Never above the pre-wedge health.
    local cur = door:getHealth()
    local hp = (st.h1 and cur >= st.h1) and st.h0 or math.min(st.h0, math.max(1, math.floor(cur / (st.mult or 1) + 0.5)))
    if instanceof(door, "IsoThumpable") and st.max0 then door:setMaxHealth(st.max0) end
    door:setHealth(math.min(hp, st.max0 or hp))
    if not st.wasLocked then setLocked(door, false) end
    md.CustomLock = st.hadCustomLock or nil
    md[CB.KEY] = nil
    door:transmitModData()
    return door
end

function CB.applyRemove(character, chair)
    local ok, why = CB.canRemove(character, chair)
    if not ok then CB.log("remove refused:", why); return false end
    local cst = chair:getModData()[CB.KEY]
    local sq = chair:getSquare()
    local door = CB.releaseDoor(cst)             -- door first, so the removal hook finds nothing left to do
    if isServer() then sq:transmitRemoveItemFromSquare(chair) else sq:RemoveTileObject(chair) end

    local inv = character:getInventory()
    local item = instanceItem("Moveables." .. cst.chair)
    if item then
        if cst.cond then item:setCondition(cst.cond) end
        inv:AddItem(item)
        sendAddItemToContainer(inv, item)
    else
        CB.log("ERROR could not recreate chair item", cst.chair)
    end

    if door then
        CB.log("removed chair", cst.chair, "door hp ->", door:getHealth(), "locked", tostring(door:isLockedByKey()))
    else
        CB.log("removed chair", cst.chair, "(door no longer there)")
    end
    return true
end
