-- ============================================================
-- OPTIONAL: two-way feedback (norns -> web)
-- ============================================================
-- The web bridge already keeps multiple PHONES in sync with each other
-- (every control message is broadcast to all connected browsers). What
-- this adds is the OTHER direction: when a parameter changes ON THE NORNS
-- itself -- someone turning E3, a pset load, MIDI map, etc. -- push that
-- value out to the web clients so their sliders/pads move too.
--
-- HOW HARD / HOW FAST: about 15 lines. The only fiddly part is that norns
-- must know the bridge's IP + port to send to. Since the bridge runs ON
-- norns (127.0.0.1) and listens on udp/10112, that's easy -- localhost.
--
-- Add this to init() (after params are created), and call
-- push_feedback(...) wherever you want norns to inform the web.

-- bridge address: the web bridge listens on 10112 on the same machine
local BRIDGE = {"127.0.0.1", 10112}

-- send a normalized 0-1 value out to the web clients for a given path.
-- `path` must match the address the web page listens for (the same string
-- the web control sends), e.g. "/param/filter_frequency" or
-- "/barcode/v1/level".
function push_feedback(path, value)
  osc.send(BRIDGE, path, {value})
end

-- ---- Example wirings ----
-- 1) Mirror a built-in /param when it changes on-device. params has a
--    set_action; wrap it so it also pushes feedback. For filter cutoff:
--
--    params:set_action("filter_frequency", function(value)
--      for i=1,6 do softcut.post_filter_fc(i,value) end
--      -- also tell the web (normalize via the controlspec):
--      push_feedback("/param/filter_frequency",
--        params:lookup_param("filter_frequency").controlspec:unmap(value))
--    end)
--
-- 2) Mirror the encoder-driven per-voice bias. In enc(), after you change
--    e.g. voice[i].level.adj, add:
--      push_feedback("/barcode/v"..i.."/level",
--                    util.linlin(-2,2,0,1, voice[i].level.adj))
--
-- NOTE: keep feedback RATE-LIMITED. Don't push on every LFO tick or every
-- redraw -- only when a value actually changes from user action, or you'll
-- flood the network. For continuous changes, throttle to ~10-20 Hz.
--
-- HONEST SCOPE NOTE: full mirroring of all 70 params requires wrapping
-- every set_action + every enc() branch. That's doable but tedious. The
-- 80/20 version: only mirror the handful of controls performers are most
-- likely to fight over (output level, filter), so phones don't show stale
-- values for those. Phone<->phone sync already works without ANY of this.
