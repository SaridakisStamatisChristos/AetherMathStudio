"""Bounded process-backed local job registry with cooperative cancellation."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess,sys,threading,uuid,time,json,shutil,os
from .core import canonical

class Jobs:
    def __init__(self,root):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True)
        self.pool=ThreadPoolExecutor(max_workers=1);self.lock=threading.RLock();self.items={};self.closed=False;self.pending=set();self.downloads={}
    def submit(self,raw):
        with self.lock:
            if self.closed:raise RuntimeError("Job manager closed")
            if len(self.pending)>=4:raise RuntimeError("Job queue full")
            if len(self.items)>=40:
                old=next((k for k,j in self.items.items() if j["state"] in ("succeeded","failed","cancelled") and k not in self.pending and not self.downloads.get(k)),None)
                if old is None:raise RuntimeError("Job registry full")
                shutil.rmtree(self.root/old,ignore_errors=True);del self.items[old]
            id=uuid.uuid4().hex;root=self.root/id;root.mkdir()
            (root/"input.json").write_bytes(canonical(raw))
            self.items[id]={"id":id,"state":"queued","summary":None,"artifacts":{},"error":None}
            self.pending.add(id)
            self.pool.submit(self._run,id)
            return self.get(id)
    def _run(self,id):
        root=self.root/id
        with self.lock:
            job=self.items[id]
            if job["state"]=="cancelled":
                shutil.rmtree(root,ignore_errors=True);self.pending.discard(id);return
            job["state"]="running"
        error=None;state="failed";result={}
        process=None
        try:
            env=os.environ.copy()
            for k in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):env[k]="1"
            process=subprocess.Popen([sys.executable,"-m","aethermathstudio.worker",str(root)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            deadline=time.monotonic()+900;cancelled_at=None
            while process.poll() is None:
                now=time.monotonic()
                if now>deadline:(root/"cancel").touch();error="Job deadline exceeded"
                if (root/"cancel").exists():
                    if cancelled_at is None:cancelled_at=now
                    if now-cancelled_at>12:process.kill();break
                time.sleep(.05)
            process.wait()
            if (root/"cancel").exists():state="failed" if error else "cancelled"
            elif process.returncode==0:
                result=json.loads((root/"result.json").read_text(encoding="utf-8"));state="succeeded"
            else:
                p=root/"error.txt";error=p.read_text(encoding="utf-8") if p.exists() else f"Worker exited {process.returncode}"
        except Exception as e:error=str(e)
        finally:
            if process is not None and process.poll() is None:process.kill();process.wait()
            with self.lock:
                if (root/"cancel").exists() and not error:state="cancelled"
                job=self.items[id]
                job.update(state=state,error=error,error_code=None if state=="succeeded" else "cancelled" if state=="cancelled" else "execution_failure",**(result if state=="succeeded" else {}))
                self.pending.discard(id)
                if state!="succeeded":shutil.rmtree(root,ignore_errors=True)
    def get(self,id):
        with self.lock:
            if id not in self.items:raise KeyError(id)
            result=json.loads(json.dumps(self.items[id],allow_nan=False))
            if result["state"]=="running":
                try:result["progress"]=json.loads((self.root/id/"progress.json").read_text(encoding="utf-8"))
                except (OSError,ValueError):pass
            return result
    def cancel(self,id):
        with self.lock:
            job=self.items[id]
            if job["state"] in ("queued","running"):
                (self.root/id/"cancel").touch()
                if job["state"]=="queued":job["state"]="cancelled"
            return self.get(id)
    def acquire_artifact(self,id,name):
        with self.lock:
            job=self.items[id]
            if job["state"]!="succeeded" or name not in job["artifacts"]:raise KeyError(name)
            path=self.root/id/name
            if path.is_symlink() or path.resolve().parent!=(self.root/id).resolve():raise KeyError(name)
            self.downloads[id]=self.downloads.get(id,0)+1
            return path
    def release_artifact(self,id):
        with self.lock:
            self.downloads[id]=max(0,self.downloads.get(id,0)-1)
    def close(self):
        with self.lock:
            self.closed=True
            for id in list(self.items):self.cancel(id)
        self.pool.shutdown(wait=True,cancel_futures=False)
