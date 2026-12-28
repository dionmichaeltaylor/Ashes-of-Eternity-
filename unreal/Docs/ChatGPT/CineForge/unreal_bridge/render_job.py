"""Run in UE editor Python. No gameplay assets modified. Dedicated transient MRQ queue.
Usage: import render_job; render_job.run(r'C:\\...\\jobs\\A01_...\\job.json')
"""
import hashlib,json,pathlib,re,traceback
import unreal
ACTIVE={}
ASSET=re.compile(r'^/Game/Cinematics/[A-Za-z0-9_/]+\.[A-Za-z0-9_]+$')
def check(ok,msg):
    if not ok: raise RuntimeError(msg)
def receipt(folder,info):
    tmp=folder/'receipt.tmp';tmp.write_text(json.dumps(info,indent=2),encoding='utf-8');tmp.replace(folder/'receipt.json')
def run(job_file):
    path=pathlib.Path(job_file).resolve();folder=path.parent;raw=path.read_bytes();j=json.loads(raw)
    check(j['schema']==1 and folder.name==j['job_id'],'Invalid job')
    check(not ACTIVE and not (folder/'receipt.json').exists() and not (folder/'frames').exists(),'Job already active or attempted; queue a new job for retries')
    check(j['profile'] in ('preview','master') and not (j['draft'] and j['profile']=='master'),'Invalid profile')
    check(j['fps']==24 and 0<j['frames']<=3600,'Unsupported rate/duration')
    for k in ('map','sequence'): check(ASSET.fullmatch(j[k]),'Invalid asset path')
    check('/Staging/' in j['map'] and '/Sequences/' in j['sequence'],'Dedicated cinematic assets only')
    check(unreal.EditorAssetLibrary.does_asset_exist(j['map']),'Staging map missing')
    sequence=unreal.load_asset(j['sequence']);check(isinstance(sequence,unreal.LevelSequence),'Sequence missing')
    rate=sequence.get_display_rate();check(rate.numerator==j['fps']*rate.denominator,'Sequence frame rate differs')
    check(sequence.get_playback_start()==0 and sequence.get_playback_end()==j['frames'],'Sequence duration differs from shot')
    subsystem=unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
    check(not subsystem.is_rendering(),'Editor already rendering')
    check(hasattr(subsystem,'render_queue_instance_with_executor_instance'),'Independent queue API unavailable; stop, do not overwrite current queue')
    queue=unreal.MoviePipelineQueue();job=queue.allocate_new_job(unreal.MoviePipelineExecutorJob)
    job.job_name=j['job_id'];job.map=unreal.SoftObjectPath(j['map']);job.sequence=unreal.SoftObjectPath(j['sequence'])
    cfg=job.get_configuration();out=cfg.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
    w,h=j['settings']['resolution']; out.output_resolution=unreal.IntPoint(w,h)
    out.output_directory=unreal.DirectoryPath(path=str(folder/'frames'));out.file_name_format='frame.{frame_number_rel}'
    out.zero_pad_frame_numbers=6;out.override_existing_output=False;out.handle_frame_count=0;out.output_frame_step=1
    out.use_custom_frame_rate=True;out.output_frame_rate=unreal.FrameRate(numerator=j['fps'],denominator=1)
    out.use_custom_playback_range=False
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
    aa=cfg.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
    aa.temporal_sample_count=j['settings']['temporal'];aa.spatial_sample_count=j['settings']['spatial'];aa.engine_warm_up_count=j['settings']['warmup']
    executor=unreal.MoviePipelinePIEExecutor();info={'job_id':j['job_id'],'renderer':'unreal-mrq','job_sha256':hashlib.sha256(raw).hexdigest(),'engine_version':unreal.SystemLibrary.get_engine_version()}
    (folder/'frames').mkdir()
    def finished(_executor,success):
        try: receipt(folder,dict(info,success=bool(success)))
        finally: ACTIVE.pop(j['job_id'],None)
    executor.on_executor_finished_delegate.add_callable(finished)
    ACTIVE[j['job_id']]=(queue,executor,finished)
    try: subsystem.render_queue_instance_with_executor_instance(queue,executor)
    except Exception:
        ACTIVE.pop(j['job_id'],None);receipt(folder,dict(info,success=False,error=traceback.format_exc()));raise
    unreal.log('CineForge submitted '+j['job_id']+'; review frames after the completion receipt.')
