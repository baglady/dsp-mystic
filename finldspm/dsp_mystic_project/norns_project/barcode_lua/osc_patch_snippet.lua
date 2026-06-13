-- ADD THIS NEAR THE END OF init(), after the voice[] table is built
-- (right before audio.level_adc_cut(1) works well):

osc.event = function(path, args, from)
  local v = args[1]

  -- generic fallback: any /param/<id> forwards straight to params:set(id, value)
  -- handles filter_frequency, filter_reso, recording, clear, reverse, quantize, etc.
  local param_id = string.match(path, "^/param/(.+)$")
  if param_id ~= nil then
    -- option-type params (reverse, quantize) are 1=off/2=on; our buttons
    -- send 0/1, so shift up by 1 for those two specifically
    if param_id == "reverse" or param_id == "quantize" then
      params:set(param_id, v + 1)
    else
      params:set(param_id, v)
    end
    return
  end

  -- global params whose IDs contain spaces -- /param/<id> won't work
  -- reliably as a literal OSC address, so route these through dedicated
  -- underscore-only paths instead:
  if path == "/barcode/rec_level" then
    params:set("rec level", v)
    return
  elseif path == "/barcode/pre_level" then
    params:set("pre level", v)
    return
  elseif path == "/barcode/rate_slew" then
    params:set("rate slew time", util.linlin(0,1,0,30,v))
    return
  elseif path == "/barcode/pan_slew" then
    params:set("pan slew time", util.linlin(0,1,0,30,v))
    return
  elseif path == "/barcode/level_slew" then
    params:set("level slew time", util.linlin(0,1,0,30,v))
    return
  end

  -- per-voice bias/lfo controls, e.g. /barcode/v1/level
  local voice_n, param = string.match(path, "/barcode/v(%d)/(%a+)")
  if voice_n == nil then return end
  local i = tonumber(voice_n)
  if i < 1 or i > 6 then return end

  if param == "level" then
    voice[i].level.adj = util.linlin(0,1,-2,2,v)
  elseif param == "pan" then
    voice[i].pan.adj = util.linlin(0,1,-2,2,v)
  elseif param == "rate" then
    voice[i].rate.adj = util.linlin(0,1,-const_num_rates,const_num_rates,v)
  elseif param == "direction" then
    voice[i].sign.adj = util.linlin(0,1,-2,2,v)
  elseif param == "start" then
    voice[i].ls.adj = util.linlin(0,1,-state.buffer_size[state.buffer],0,v)
  elseif param == "endpos" then
    voice[i].le.adj = util.linlin(0,1,0,state.buffer_size[state.buffer],v)
  elseif param == "level_lfo" then
    voice[i].level.lfo_period = util.linlin(0,1,1,50,v)
  elseif param == "pan_lfo" then
    voice[i].pan.lfo_period = util.linlin(0,1,1,50,v)
  elseif param == "rate_lfo" then
    voice[i].rate.lfo_period = util.linlin(0,1,1,50,v)
  elseif param == "direction_lfo" then
    voice[i].sign.lfo_period = util.linlin(0,1,1,50,v)
  elseif param == "startend_lfo" then
    voice[i].ls.lfo_period = util.linlin(0,1,1,50,v)
    voice[i].le.lfo_period = util.linlin(0,1,1,50,v)
  end
end
