import json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
R="london/results/"
H=[1,3,6,12,24]
def base(p):
    d=json.load(open(R+p)); out={}
    for r in d: out.setdefault(r['method'],{})[r['horizon_hours']]=r['mae']
    return out
b3=base("protocol_v3/baselines_test.json")
st=[2.343,2.942,3.489,3.975,4.502]; lag=[2.334,2.911,3.445,3.976,4.474]
plt.rcParams.update({"font.size":8,"axes.titlesize":8.5,"legend.fontsize":7})
fig,ax=plt.subplots(1,2,figsize=(7.16,2.45))
a=ax[0]
for m,lab,c in [("station_train_mean","Station mean","#bbbbbb"),("same_hour_yesterday","Same-hour-yesterday","#999999"),("persistence","Persistence","#555555"),("ridge","Ridge (lags + weather)","#CC79A7")]:
    a.plot(H,[b3[m][h] for h in H],"o-",color=c,label=lab,ms=3.5)
a.plot(H,st,"o-",color="#0072B2",label="ST-PIGNN",ms=3.5)
a.plot(H,lag,"o--",color="#D55E00",label="ST-PIGNN + daily lag",ms=3.5)
a.set_xticks(H);a.set_xlabel("Forecast horizon (h)");a.set_ylabel("MAE (µg/m³)")
a.set_title("(a) London 2025 test (scored once), 107,571 pairs/horizon")
a.set_ylim(2.1,6.6); a.set_yticks([2.5,3,3.5,4,4.5,5,5.5])
a.legend(loc="upper center",frameon=False,ncol=3,fontsize=6.3,columnspacing=0.8,handlelength=1.6)
a=ax[1]
v1=[(-0.179,-0.246,-0.127),(-0.221,-0.288,-0.159),(-0.232,-0.316,-0.150),(-0.184,-0.272,-0.098),(-0.102,-0.165,-0.042)]
v3=[(-0.826,-1.315,-0.485),(-0.510,-0.732,-0.339),(-0.499,-0.721,-0.335),(-0.380,-0.561,-0.239),(-0.056,-0.187,0.063)]
for data,lab,c,off in [(v1,"2024 test, 21 stations","#009E73",-0.3),(v3,"2025 test, 13 stations","#0072B2",0.3)]:
    x=[h+off for h in H]; y=[d[0] for d in data]
    a.errorbar(x,y,yerr=[[d[0]-d[1] for d in data],[d[2]-d[0] for d in data]],fmt="o-",color=c,capsize=2.5,ms=3.5,label=lab)
a.axhline(0,color="k",lw=0.8)
a.set_xticks(H);a.set_xlabel("Forecast horizon (h)");a.set_ylabel("ΔMAE vs ridge (µg/m³)")
a.set_title("(b) ST-PIGNN − ridge, 7-day block 95% CI")
a.legend(loc="lower right",frameon=False)
fig.tight_layout(pad=0.4)
fig.savefig("papers/ieee_conference/figures/ldn_results.pdf"); 
