"""Local Windows development control center. Python 3.10+ / tkinter / Node 18+.
No automatic imports, packaging, process kills, or project modifications.
Only one dashboard job runs at a time. QuickPlay dispatches a separate Unreal process.
"""
import os,sys,subprocess,threading,queue,shutil
from pathlib import Path
import tkinter as tk
from tkinter import ttk,messagebox
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
NODE=shutil.which("node")
PS=shutil.which("powershell.exe")
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Ashes of Eternity | Development Accelerator 2.0")
        self.geometry("1020x720");self.minsize(760,520)
        self.busy=False;self.messages=queue.Queue();self.buttons=[]
        body=ttk.Frame(self,padding=16);body.pack(fill="both",expand=True)
        ttk.Label(body,text="Ashes of Eternity — Development Control Center",font=("Segoe UI",17,"bold")).pack(anchor="w")
        ttk.Label(body,text=str(ROOT)).pack(anchor="w",pady=(2,12))
        controls=ttk.Frame(body);controls.pack(fill="x")
        self.map=tk.StringVar(value="/Game/Maps/Greyhaven_Lane")
        self.engine=tk.StringVar(value=os.environ.get("AOE_UE_ROOT",""))
        ttk.Label(controls,text="Engine root (optional)").grid(row=0,column=0,sticky="w")
        ttk.Entry(controls,textvariable=self.engine).grid(row=0,column=1,columnspan=3,sticky="ew",padx=5)
        ttk.Label(controls,text="Map").grid(row=1,column=0,sticky="w")
        ttk.Combobox(controls,textvariable=self.map,values=["/Game/Maps/Greyhaven_Lane","/Game/Maps/Greyhaven"],state="readonly").grid(row=1,column=1,columnspan=3,sticky="ew",padx=5,pady=5)
        controls.columnconfigure(1,weight=1)
        actions=ttk.Frame(body);actions.pack(fill="x",pady=8)
        for i,(label,fn) in enumerate([
            ("Plan changed source tasks",lambda:self.pipeline("plan")),
            ("Generate changed sources",lambda:self.pipeline("run")),
            ("Baseline build timings",lambda:self.power("Baseline")),
            ("Incremental C++ build",lambda:self.power("Build")),
            ("Quick Play (current build)",self.quick),
            ("Development/runtime report",lambda:self.power("Report")),
            ("Core checks",self.tests),
            ("Production queue",self.backlog),
            ("Open evidence folder",self.open_results)]):
            btn=ttk.Button(actions,text=label,command=fn)
            btn.grid(row=i//3,column=i%3,padx=3,pady=3,sticky="ew");self.buttons.append(btn)
        for i in range(3):actions.columnconfigure(i,weight=1)
        self.status=tk.StringVar(value="Ready — commands operate only on explicit request.")
        ttk.Label(body,textvariable=self.status).pack(anchor="w",pady=4)
        self.log=tk.Text(body,wrap="word",height=18);self.log.pack(fill="both",expand=True)
        self.protocol("WM_DELETE_WINDOW",self.close);self.after(100,self.drain)
    def emit(self,text):self.log.insert("end",text+"\n");self.log.see("end")
    def run(self,args):
        if self.busy:return
        if not args[0]:
            messagebox.showerror("Missing dependency","Install required Node.js / Windows PowerShell first.");return
        self.busy=True
        for b in self.buttons:b.configure(state="disabled")
        self.status.set("Running — inspect output below.");self.emit("\n> "+subprocess.list2cmdline([str(x) for x in args]))
        def worker():
            try:
                env=dict(os.environ);env["AOE_PYTHON"]=sys.executable;env["PYTHONUNBUFFERED"]="1"
                p=subprocess.Popen([str(x) for x in args],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors="replace")
                for line in p.stdout:self.messages.put(("log",line.rstrip()))
                self.messages.put(("done",p.wait()))
            except Exception as e:self.messages.put(("log",str(e)));self.messages.put(("done",-1))
        threading.Thread(target=worker,daemon=True).start()
    def pipeline(self,mode):
        if mode=="run" and not messagebox.askyesno("Generate source assets","Generate changed source packs in Saved/Accelerator2 only? No Unreal imports."):return
        self.run([NODE,HERE/"pipeline.mjs",mode])
    def power(self,mode):
        args=[PS,"-NoProfile","-File",HERE.parent/"accelerate.ps1","-Mode",mode,"-Map",self.map.get()]
        if self.engine.get():args+=["-EngineRoot",self.engine.get()]
        self.run(args)
    def quick(self):
        if messagebox.askyesno("Quick Play","Launch existing binaries without rebuilding? Verify source and content are current."):
            self.power("QuickPlay")
    def tests(self):self.run([NODE,HERE/"test_core.mjs"])
    def backlog(self):self.emit((HERE/"production_queue.json").read_text(encoding="utf-8"))
    def open_results(self):
        p=ROOT/"Saved"/"Accelerator2";p.mkdir(parents=True,exist_ok=True)
        if os.name=="nt":os.startfile(str(p))
        else:self.emit(str(p))
    def close(self):
        if self.busy:
            messagebox.showwarning("Job running","Finish the current job before closing.");return
        self.destroy()
    def drain(self):
        try:
            while True:
                kind,value=self.messages.get_nowait()
                if kind=="log":self.emit(str(value))
                else:
                    self.busy=False;self.status.set(f"Job exited {value}. Inspect logs; exit 0 is not art approval.")
                    for b in self.buttons:b.configure(state="normal")
        except queue.Empty:pass
        self.after(100,self.drain)
if __name__=="__main__":App().mainloop()
