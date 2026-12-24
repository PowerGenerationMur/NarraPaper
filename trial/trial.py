# Reads real headlines with the app's own reader, then writes down what a speech recogniser hears.
import json,subprocess,sys,base64,re
S={'ar':["انفجار مجهول يودي بحياة طفلين في بغداد","سجل سعر الصرف 168,500 دينار مقابل 100 دولار، بارتفاع نسبته 3.5% عن يوم أمس.","أعلنت وزارة الصحة تسجيل 27 إصابة في محافظة ذي قار خلال عام 2026.","قال رئيس الوزراء محمد شياع السوداني إن الحكومة ملتزمة بدعم إقليم كردستان وصرف رواتب الموظفين قبل الساعة 10:30.","بلغت صادرات النفط 3.4 مليون برميل يومياً من موانئ البصرة والفاو وأم قصر."],
'en':["Oil prices rise 3.5% as Iraq's exports hit 3.4 million barrels a day","The central bank in Baghdad sold $250 million on Tuesday, an official told Reuters.","Prime Minister Mohammed Shia al-Sudani met the governor of Erbil and Kurdistan's leaders.","The U.S. Navy said two ships were hit in the Red Sea near Hodeidah in Yemen.","Residents of Mosul, Kirkuk and Nasiriyah reported power cuts lasting 12 hours."]}
l=sys.argv[1];json.dump([{'key':l+'test','lang':l,'lines':S[l]}],open('voice-todo.json','w'))
subprocess.run([sys.executable,'trial/voice.py',l,'0','1','5'],check=True)
from faster_whisper import WhisperModel;import soundfile as sf,numpy as np
subprocess.run(['ffmpeg','-loglevel','error','-y','-i',f'out/{l}test.mp3','-ar','16000','-ac','1','a.wav'],check=True)
y,_=sf.read('a.wav',dtype='float32');t=json.load(open(f'out/{l}-0.json'))[l+'test']['t'];m=WhisperModel('large-v3',device='cpu',compute_type='int8')
for i,x in enumerate(S[l]):
    print('SAID ',x);print('HEARD',' '.join(s.text for s in m.transcribe(y[int(t[i]*16000):int(t[i+1]*16000)],language=l,beam_size=5)[0]),f'{t[i+1]-t[i]:.1f}s')
print('AUDIO',l,base64.b64encode(open(f'out/{l}test.mp3','rb').read()).decode())
