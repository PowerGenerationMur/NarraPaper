import sys;N=int(sys.argv[1]);import base64,subprocess,json,numpy as np;sys.argv=['voice.py','ar','0','1','30'];sys.path.insert(0,'tools');import os;os.makedirs('out',exist_ok=True)
import voice
L=["الداخلية تعلن حصيلة اليوم 2 من عملية \"قبضة العدالة\" في ميسان","أعلنت وزارة الداخلية العراقية، يوم الخميس، إلقاء القبض على 110 متهمين بجرائم الإرهاب والقتل والسرقة والمخدرات، وضبط 61 قطعة سلاح في 3 محافظات.","وفي بغداد، أعادت قيادة العمليات فتح شارع حيوي في الكرادة بعد 20 عاماً على غلقه.","وانخفض سعر صرف الدولار في أسواق العاصمة، ليسجل 168300 دينار مقابل كل 100 دولار."]
say=voice.arabic();a=[say(L[N])];voice.story('sample',a);print('FILE sample-%d 0'%N+'',base64.b64encode(open('out/sample.mp3','rb').read()).decode())
