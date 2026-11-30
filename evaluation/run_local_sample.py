import os,sys,time,json,subprocess,urllib.request,pathlib
os.environ['INVOICE_PROVIDER']='local';os.environ.pop('SARVAM_API_KEY',None)
root=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from app.services.document_processor import process_document
from evaluation.evaluate import compare_field,FIELDS
name=sys.argv[1];out=root/'evaluation/local_outputs';out.mkdir(exist_ok=True)
# Start your local llama-server first as described in docs/LOCAL_MODEL.md.
t=time.monotonic()
try:
 result=process_document(root/'InvoiceOpsAI_eval_pack/pdfs'/name)
 gt=json.load(open(root/'evaluation/ground_truth.json'))[name]
 actual=result['invoices'][0]['invoice_data']; checks={k:compare_field(actual[k],gt[k]) for k in FIELDS}
 record={'filename':name,'model':'Qwen2.5-0.5B-Instruct Q4_K_M','provider':'local llama.cpp CPU','seconds':round(time.monotonic()-t,2),'correct_fields':sum(checks.values()),'field_checks':checks,'actual_response':result}
except Exception as e:record={'filename':name,'error':str(e),'seconds':round(time.monotonic()-t,2),'correct_fields':0}
(out/(name+'.json')).write_text(json.dumps(record,indent=2));print(json.dumps({k:v for k,v in record.items() if k!='actual_response'}))
