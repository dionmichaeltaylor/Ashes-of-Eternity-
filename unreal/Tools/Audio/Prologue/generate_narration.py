"""Generate private prologue clips using the owner's existing ElevenLabs voice.
Dry-run by default; no voice cloning, fallback voice, key logging or Git operations.
Python 3.9+; standard library only."""
import argparse, getpass, hashlib, json, os, re, sys
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote
from urllib.error import HTTPError, URLError

def passages(path):
    text=path.read_text(encoding="utf-8-sig")
    result={}
    for match in re.finditer(r"(?m)^\*\*(N0[1-5])\s+—[^\n]*\*\*\s*\n>\s*([^\n]+)",text):
        k,v=match.groups()
        if k in result:raise ValueError("Duplicate cue "+k)
        result[k]=v.strip()
    if sorted(result)!=["N01","N02","N03","N04","N05"]:
        raise ValueError("Expected exact N01–N05 recording passages in Draft 02 Markdown")
    return dict(sorted(result.items()))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--treatment",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True,help="New private output folder, outside public repository")
    p.add_argument("--voice-id",default=os.getenv("AOE_NARRATOR_VOICE_ID"))
    p.add_argument("--model-id",default=os.getenv("AOE_NARRATOR_MODEL_ID"))
    p.add_argument("--settings",type=Path,help="Optional local JSON voice_settings from exact audition history")
    p.add_argument("--prompt-key",action="store_true",help="Read API key privately from an interactive terminal")
    p.add_argument("--generate",action="store_true",help="Explicitly authorize paid API calls")
    a=p.parse_args()
    cues=passages(a.treatment)
    if a.out.exists():p.error("Output directory already exists; choose a new private folder")
    repo=Path(__file__).resolve().parents[4]
    out=a.out.resolve()
    if out==repo or repo in out.parents:p.error("Keep narration output outside repository")
    print("Prepared",len(cues),"cues,",sum(map(len,cues.values())),"characters. No Vessel line.")
    if not a.generate:
        print("Dry-run only; no audio generated or credit spent.");return
    if not a.voice_id or not a.model_id:p.error("Set exact voice and model IDs from original audition")
    key=os.getenv("ELEVENLABS_API_KEY")
    if a.prompt_key:
        if not sys.stdin.isatty():p.error("Use --prompt-key in your own interactive terminal")
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("error",getpass.GetPassWarning)
            try:key=getpass.getpass("ElevenLabs API key (hidden): ").strip()
            except getpass.GetPassWarning:p.error("Secure input unavailable; refusing to echo API key")
    if not key:p.error("Set local ELEVENLABS_API_KEY or use --prompt-key")
    if not re.fullmatch(r"[A-Za-z0-9_-]+",a.voice_id):p.error("Invalid voice ID")
    settings=json.loads(a.settings.read_text(encoding="utf-8")) if a.settings else None
    if settings is not None and not isinstance(settings,dict):p.error("Settings must be a JSON object")
    a.out.mkdir(parents=True,exist_ok=False)
    manifest={"status":"generated_unreviewed","model_id":a.model_id,"script_sha256":hashlib.sha256(a.treatment.read_bytes()).hexdigest(),"clips":[]}
    def receipt():
        (a.out/"generation_receipt.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    receipt()
    for cue,spoken in cues.items():
        body={"text":spoken,"model_id":a.model_id}
        if settings is not None:body["voice_settings"]=settings
        req=Request("https://api.elevenlabs.io/v1/text-to-speech/"+quote(a.voice_id,safe="")+"?output_format=mp3_44100_128",data=json.dumps(body).encode("utf-8"),headers={"xi-api-key":key,"Content-Type":"application/json","Accept":"audio/mpeg"},method="POST")
        try:
            with urlopen(req,timeout=180) as response:
                if not response.headers.get("Content-Type","").startswith("audio/"):raise ValueError("Unexpected non-audio response")
                audio=response.read()
            if not audio:raise ValueError("Empty audio response")
            dest=a.out/(cue+".mp3")
            with dest.open("xb") as f:f.write(audio)
            manifest["clips"].append({"cue":cue,"file":dest.name,"bytes":len(audio),"sha256":hashlib.sha256(audio).hexdigest()})
            receipt();print("Generated",cue,flush=True)
        except (HTTPError,URLError,TimeoutError,ValueError,OSError) as e:
            manifest["status"]="partial_or_failed";receipt()
            print("Stopped on",cue,"HTTP status",getattr(e,"code","n/a"),file=sys.stderr)
            raise SystemExit(1)
    manifest["status"]="all_cues_generated_unreviewed";receipt()
    print("Generation complete. Listen and verify identity, words, pronunciation, rights and timing before integration.")
if __name__=="__main__":main()
