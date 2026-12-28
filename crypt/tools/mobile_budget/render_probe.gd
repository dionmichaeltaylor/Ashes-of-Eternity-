extends RefCounted
## Actual rendering counters. Headless or unsupported timing is NA, never
## interpreted as successful zero milliseconds. Device/renderer explicitly labeled.
static func percentile(values:Array,p:float)->Variant:
	if values.is_empty():return null
	var sorted:=values.duplicate();sorted.sort()
	var n:=clampf(p,0,1)*(sorted.size()-1);var a:=floori(n);var b:=ceili(n)
	return lerpf(float(sorted[a]),float(sorted[b]),n-a)
static func metric(values:Array)->Dictionary:
	return {"count":values.size(),"p50":percentile(values,.5),"p95":percentile(values,.95),"p99":percentile(values,.99)}
static func positive(values:Array)->Array:
	return values.filter(func(v):return is_finite(float(v)) and float(v)>0.0)
static func sample(viewport:Viewport,tree:SceneTree,frames:int=180,warmup:int=60,label:String="")->Dictionary:
	var rid:=viewport.get_viewport_rid()
	var info={"label":label,"engine":Engine.get_version_info().string,"os":OS.get_name(),"renderer":RenderingServer.get_current_rendering_method(),"adapter":RenderingServer.get_video_adapter_name(),"viewport":[viewport.get_visible_rect().size.x,viewport.get_visible_rect().size.y],"scale_3d":viewport.scaling_3d_scale,"msaa":viewport.msaa_3d,"requested_warmup_frames":warmup,"requested_samples":frames}
	if DisplayServer.get_name()=="headless" or RenderingServer.get_rendering_device()==null:
		info["timings_available"]=false;info["reason"]="headless or unsupported RenderingDevice; no performance claim";return info
	RenderingServer.viewport_set_measure_render_time(rid,true)
	for i in maxi(2,warmup):
		await tree.process_frame
		await RenderingServer.frame_post_draw
	var wall:Array=[];var cpu:Array=[];var gpu:Array=[];var setup:Array=[];var draws:Array=[];var prims:Array=[];var objs:Array=[];var mem:Array=[];var buffers:Array=[];var video:Array=[]
	var last:=Time.get_ticks_usec()
	for i in maxi(1,frames):
		await tree.process_frame
		await RenderingServer.frame_post_draw
		var now:=Time.get_ticks_usec();wall.append((now-last)/1000.0);last=now
		cpu.append(RenderingServer.viewport_get_measured_render_time_cpu(rid))
		gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
		setup.append(RenderingServer.get_frame_setup_time_cpu())
		draws.append(RenderingServer.viewport_get_render_info(rid,RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE,RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME))
		prims.append(RenderingServer.viewport_get_render_info(rid,RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE,RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME))
		objs.append(RenderingServer.viewport_get_render_info(rid,RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE,RenderingServer.VIEWPORT_RENDER_INFO_OBJECTS_IN_FRAME))
		mem.append(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED))
		buffers.append(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED))
		video.append(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED))
	RenderingServer.viewport_set_measure_render_time(rid,false)
	info["timings_available"]=not positive(gpu).is_empty()
	info["metrics"]={"wall_frame_ms":metric(wall),"render_cpu_ms":metric(positive(cpu)),"render_gpu_ms":metric(positive(gpu)),"render_setup_cpu_ms":metric(positive(setup)),"visible_draw_calls":metric(positive(draws)),"visible_primitives":metric(positive(prims)),"visible_objects":metric(positive(objs)),"texture_mem_reported_bytes":metric(positive(mem)),"buffer_mem_reported_bytes":metric(positive(buffers)),"video_mem_reported_bytes":metric(positive(video))}
	info["raw_samples"]={"wall_ms":wall,"render_cpu_ms":cpu,"render_gpu_ms":gpu,"draw_calls":draws,"primitives":prims,"texture_mem_reported_bytes":mem}
	info["wall_frames_over_16_67_ms"]=wall.filter(func(v):return v>16.67).size()
	info["limitations"]="Driver-reported device/viewport stats; 3D visible pass only; CPU render time excludes game scripts. Do not extrapolate software Vulkan to M2. Fixed camera is not combat stress."
	return info
