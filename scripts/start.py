"""Launch FastAPI and Streamlit together; stop both when the terminal closes."""
import argparse, os, socket, subprocess, sys, time, webbrowser, signal
from pathlib import Path
import httpx

ROOT=Path(__file__).resolve().parents[1]

def choose_api_port():
    for port in range(8000,8011):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1",port))
                return port
            except OSError:
                continue
    raise RuntimeError("No available API port in the range 8000–8010.")

def stop(process):
    if process and process.poll() is None:
        process.terminate()
        try: process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--mode",choices=["lite","full","ollama"],default="lite")
    args=parser.parse_args()
    port=choose_api_port()
    env=os.environ.copy()
    env.update(DOC_RETRIEVAL="semantic" if args.mode=="full" else "lite",
               DOC_QA={"full":"hf","ollama":"ollama","lite":"extractive"}[args.mode],
               DOC_API_URL=f"http://127.0.0.1:{port}",
               OMP_NUM_THREADS=env.get("OMP_NUM_THREADS","2"),
               MKL_NUM_THREADS=env.get("MKL_NUM_THREADS","2"))
    def handle_termination(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, handle_termination)
    backend=frontend=None
    try:
        backend=subprocess.Popen([sys.executable,"-m","uvicorn","docuquery.api:app",
                                  "--host","127.0.0.1","--port",str(port)],cwd=ROOT,env=env)
        for _ in range(45):
            if backend.poll() is not None:
                raise RuntimeError("FastAPI stopped unexpectedly. Check the terminal log.")
            try:
                if httpx.get(env["DOC_API_URL"]+"/health",timeout=1,trust_env=False).status_code==200:
                    break
            except httpx.HTTPError: pass
            time.sleep(1)
        else:
            raise RuntimeError("FastAPI did not become ready.")
        print(f"API: {env['DOC_API_URL']}/docs",flush=True)
        print("Starting dashboard at http://localhost:8501",flush=True)
        frontend=subprocess.Popen([sys.executable,"-m","streamlit","run","app.py",
                                   "--server.address=127.0.0.1","--server.port=8501"],cwd=ROOT,env=env)
        try: webbrowser.open("http://localhost:8501")
        except Exception: pass
        return frontend.wait()
    except KeyboardInterrupt:
        return 0
    finally:
        stop(frontend)
        stop(backend)
if __name__=="__main__":
    raise SystemExit(main())
