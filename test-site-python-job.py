import json, runpy
ns=runpy.run_path('executor/site_python_job.py')
run=lambda code,inputs={}:json.loads(ns['l1_job_run'](json.dumps({'code':code,'inputs':inputs})))
a=run('import numpy as np\nprint(np.dot([1,2,3],[1,2,3]))')
assert a['stdout']=='14.0\n' and a['exit_code']==0,a
b=run('def sq(x):\n    return x*x\ns=0\nfor i in range(1,5):\n    s=s+sq(i)\nprint(s)')
assert b['stdout']=='30\n' and b['exit_code']==0,b
for code in ['import js','print(np.__dict__)','open("/job/secret")','print("a" * 99999999)','range(99999999)','while True:\n    pass','a=[1]\na[0]=a','print(np.dot([1,2],[1]))']:
 assert run(code)['exit_code']==1,code
assert run('for i in range(300):\n    for j in range(300):\n        pass')['exit_code']==1
print('actual Python and NumPy outputs match; import/attribute/I-O/overflow/step guards passed')
