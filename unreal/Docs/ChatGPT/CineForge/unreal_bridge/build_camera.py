"""Generate one new shot sequence from real staged camera and END marker.
Requires current saved /Game/Cinematics/Staging/... map, a unique CineCameraActor
label CF_<shot>_CAM, unique actor label CF_<shot>_END, both world-root actors.
A saved shot-specific performance subsequence can be supplied; this is not a facial animator.
"""
import re,unreal

def check(ok,msg):
    if not ok:raise RuntimeError(msg)
def construct(shot_id,frames,lens,version=1,performance_sequence=None):
    check(re.fullmatch(r'[A-Z][0-9]{2}',shot_id) and isinstance(frames,int) and frames>1,'Invalid shot')
    check(isinstance(version,int) and version>0 and 18<=lens<=135,'Invalid version/lens')
    world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    check(world and world.get_path_name().startswith('/Game/Cinematics/Staging/'),'Open dedicated cinematic staging map')
    actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    def find(label):
        matches=[a for a in actors if a.get_actor_label()==label];check(len(matches)==1,'Missing/duplicate '+label);return matches[0]
    cam=find('CF_'+shot_id+'_CAM');end=find('CF_'+shot_id+'_END')
    check(isinstance(cam,unreal.CineCameraActor),'Expected CineCameraActor')
    check(not cam.get_attach_parent_actor() and not end.get_attach_parent_actor(),'Use unattached world-root markers')
    check(abs(cam.get_cine_camera_component().current_focal_length-lens)<0.1,'Set staged camera focal length first')
    package='/Game/Cinematics/Sequences';name=f'LS_{shot_id}_v{version:03d}'
    check(not unreal.EditorAssetLibrary.does_asset_exist(package+'/'+name),'Version exists')
    perf=None
    if performance_sequence:
        check(performance_sequence.startswith('/Game/Cinematics/Sequences/'),'Use cinematic performance sequence')
        perf=unreal.load_asset(performance_sequence);check(isinstance(perf,unreal.LevelSequence),'Performance missing')
        rate=perf.get_display_rate();check(rate.numerator==24*rate.denominator and perf.get_playback_start()==0 and perf.get_playback_end()==frames,'Performance range must exactly match shot')
        # A nested performance sequence cannot own a competing camera cut.
        check(not any(isinstance(t,(unreal.MovieSceneCameraCutTrack,unreal.MovieSceneSubTrack)) for t in perf.get_tracks()),'Performance sequence must contain no cuts or nested subtracks')
    seq=unreal.AssetToolsHelpers.get_asset_tools().create_asset(name,package,unreal.LevelSequence,unreal.LevelSequenceFactoryNew());check(seq,'Cannot create sequence')
    try:
        seq.set_display_rate(unreal.FrameRate(numerator=24,denominator=1));seq.set_playback_start(0);seq.set_playback_end(frames)
        binding=seq.add_possessable(cam);track=binding.add_track(unreal.MovieScene3DTransformTrack);section=track.add_section();section.set_range(0,frames)
        channels=section.get_all_channels() if hasattr(section,'get_all_channels') else section.get_channels()
        check(len(channels)==9,'Unexpected transform channels; inspect local API')
        # Unreal canonical transform channel order: translation XYZ, rotation XYZ (roll/pitch/yaw), scale XYZ.
        names=[str(ch.channel_name) for ch in channels]
        expected=['Location.X','Location.Y','Location.Z','Rotation.X','Rotation.Y','Rotation.Z','Scale.X','Scale.Y','Scale.Z']
        check(names==expected,'Transform channels differ: '+repr(names))
        def values(actor):
            pos=actor.get_actor_location();rot=actor.get_actor_rotation();sc=cam.get_actor_scale3d();return [pos.x,pos.y,pos.z,rot.roll,rot.pitch,rot.yaw,sc.x,sc.y,sc.z]
        start=values(cam);finish=values(end)
        for i in range(3,6):finish[i]=start[i]+((finish[i]-start[i]+180)%360-180)
        for ch,a,b in zip(channels,start,finish):
            ch.add_key(unreal.FrameNumber(0),a);ch.add_key(unreal.FrameNumber(frames-1),b)
        cuts=seq.add_track(unreal.MovieSceneCameraCutTrack);cut=cuts.add_section();cut.set_range(0,frames);cut.set_camera_binding_id(unreal.MovieSceneSequenceExtensions.get_binding_id(seq,binding))
        if perf:
            sub=seq.add_track(unreal.MovieSceneSubTrack).add_section();sub.set_sequence(perf);sub.set_range(0,frames)
        check(unreal.EditorAssetLibrary.save_loaded_asset(seq),'Save failed')
    except Exception:
        unreal.log_error('Incomplete new sequence. Inspect it; never delete or overwrite automatically.');raise
    unreal.LevelSequenceEditorBlueprintLibrary.open_level_sequence(seq)
    unreal.log('Created '+seq.get_path_name()+'; inspect animation, focus, framing and staging before render.')
    return seq.get_path_name()
