-- ChairBarricade dev test: right-click a floor tile to spawn the tilted chair sprites.
-- Temporary. Only checks that the custom tilesheet, depth map and geometry load and line up with doors.

local CB = {}
CB.TAG = "[ChairBarricade]"
function CB.log(...)
    local parts = { CB.TAG }
    for i = 1, select("#", ...) do parts[#parts + 1] = tostring(select(i, ...)) end
    print(table.concat(parts, " "))
end

local VARIANTS = {
    { sprite = "chairbarricade_tilted_01_0", label = "door on NORTH edge of this tile" },
    { sprite = "chairbarricade_tilted_01_1", label = "door on WEST edge of this tile" },
}

local function findTestChair(square)
    local objs = square:getObjects()
    for i = 0, objs:size() - 1 do
        local o = objs:get(i)
        if o and o:getName() == "CB_TestChair" then return o end
    end
    return nil
end

local function spawn(square, spriteName)
    if getSprite(spriteName) == nil then
        CB.log("ERROR sprite not loaded:", spriteName, "(pack/tiledef did not register)")
        return
    end
    local obj = IsoObject.new(square, spriteName, "CB_TestChair")
    square:AddTileObject(obj)
    CB.log("spawned", spriteName, "at", square:getX(), square:getY(), square:getZ())
end

local function remove(square)
    local o = findTestChair(square)
    if o then square:RemoveTileObject(o); CB.log("removed test chair at", square:getX(), square:getY()) end
end

local function onFill(playerNum, context, worldobjects, test)
    if test then return end
    local square = nil
    for _, o in ipairs(worldobjects) do
        if o and o.getSquare and o:getSquare() then square = o:getSquare(); break end
    end
    if not square then return end
    local sub = ISContextMenu:getNew(context)
    context:addSubMenu(context:addOption("ChairBarricade (dev)"), sub)
    for _, v in ipairs(VARIANTS) do
        sub:addOption("Spawn tilted chair: " .. v.label, square, spawn, v.sprite)
    end
    if findTestChair(square) then sub:addOption("Remove test chair", square, remove) end
end

Events.OnFillWorldObjectContextMenu.Add(onFill)
Events.OnGameStart.Add(function()
    CB.log("dev spawn loaded; sprite 0 =", tostring(getSprite("chairbarricade_tilted_01_0") ~= nil),
           "sprite 1 =", tostring(getSprite("chairbarricade_tilted_01_1") ~= nil))
end)
