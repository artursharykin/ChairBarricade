require "ChairBarricade/CB_Shared"

-- If a wedged chair disappears any other way (sledgehammer, fire, admin removal), release the door
-- so it isn't stuck locked forever. Runs where the world is authoritative (server, or singleplayer).
local CB = ChairBarricade
Events.OnObjectAboutToBeRemoved.Add(function(obj)
    if isClient() or not obj or obj:getName() ~= CB.OBJ_NAME then return end
    local cst = CB.data(obj)
    if cst and CB.releaseDoor(cst) then CB.log("chair removed by other means; door released at", cst.dx, cst.dy, cst.dz) end
end)
