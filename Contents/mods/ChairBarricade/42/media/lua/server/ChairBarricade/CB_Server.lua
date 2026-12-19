require "ChairBarricade/CB_Shared"

local CB = ChairBarricade
Events.OnObjectAboutToBeRemoved.Add(function(obj)
    if isClient() or not obj or obj:getName() ~= CB.OBJ_NAME then return end
    local cst = CB.data(obj)
    if cst and CB.releaseDoor(cst) then CB.log("chair removed by other means; door released at", cst.dx, cst.dy, cst.dz) end
end)
