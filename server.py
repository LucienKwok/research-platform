"""本机科研助手。密钥只从环境变量读取。"""
import os, json, urllib.request, urllib.error
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
PROVIDERS={
 "deepseek":("https://api.deepseek.com/chat/completions","DEEPSEEK_API_KEY","deepseek-chat"),
 "qwen":(os.getenv("QWEN_BASE_URL",""),"QWEN_API_KEY",os.getenv("QWEN_MODEL","qwen-plus")),
 "minimax":("https://api.minimax.cn/v1/chat/completions","MINIMAX_API_KEY",os.getenv("MINIMAX_MODEL","MiniMax-M2.5"))
}
class Handler(SimpleHTTPRequestHandler):
 def do_POST(self):
  if self.path!="/api/chat": self.send_error(404);return
  try:
   if self.headers.get("Origin") not in (None,"http://127.0.0.1:8765","http://localhost:8765"): raise ValueError("请求来源不受允许")
   n=int(self.headers.get("Content-Length","0"))
   if n<=0 or n>40000: raise ValueError("输入内容过长")
   d=json.loads(self.rfile.read(n));provider=d.get("provider");prompt=d.get("prompt","").strip()
   if provider not in PROVIDERS or not prompt: raise ValueError("请选择服务商并填写问题")
   url,keyname,model=PROVIDERS[provider];key=os.getenv(keyname,"")
   if not key: raise ValueError("请在本机设置 "+keyname)
   if provider=="qwen":
    if not url.startswith("https://") or not (".maas.aliyuncs.com/compatible-mode/v1" in url or "dashscope.aliyuncs.com/compatible-mode/v1" in url): raise ValueError("请设置官方千问兼容接口 QWEN_BASE_URL")
    url=url.rstrip("/")+"/chat/completions"
   payload=json.dumps({"model":model,"messages":[{"role":"system","content":"你是社科科研入门辅导员。使用中文，区分事实和推测，不编造文献。"},{"role":"user","content":prompt}],"max_tokens":1200}).encode()
   req=urllib.request.Request(url,data=payload,headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
   with urllib.request.urlopen(req,timeout=90) as response: result=json.load(response)
   answer=result["choices"][0]["message"].get("content","");data={"answer":answer}
   self.respond(200,data)
  except (ValueError,KeyError,json.JSONDecodeError) as e: self.respond(400,{"error":str(e)})
  except urllib.error.HTTPError as e: self.respond(502,{"error":"模型服务返回 HTTP "+str(e.code)+"，请检查密钥、模型权限和额度。"})
  except Exception: self.respond(502,{"error":"无法连接模型服务，请检查网络及服务配置。"})
 def respond(self,status,data):
  b=json.dumps(data,ensure_ascii=False).encode();self.send_response(status);self.send_header("Content-Type","application/json; charset=utf-8");self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(b)));self.end_headers();self.wfile.write(b)
if __name__=="__main__":
 print("研途运行于 http://127.0.0.1:8765")
 ThreadingHTTPServer(("127.0.0.1",8765),Handler).serve_forever()
