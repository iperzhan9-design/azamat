# Барлық уақыт (секунд) осында: анимация да, дыбыс та осы файлдан оқиды.
import json
def S(i,d,tr,*c): return {"id":i,"dur":d,"transition":tr,"cues":[{"n":n,"t":t,"s":s} for n,t,s in c]}
scenes=[
S("hook",4.6,"boot",("boot",0.0,"startup"),("clock",0.25,"tick"),("line1",0.5,"impact_soft"),("order",1.35,"notify"),("line2",1.9,"riser_hit"),("title",2.95,"impact_big")),
S("shop",6.6,"glitch",("land",0.05,"whoosh_down"),("shelves",0.25,"mech_slide"),("people",1.3,"ui_pop"),("title",1.9,"sweep"),("register",3.6,"register"),("scan",4.8,"scan")),
S("team",8.4,"whip",("desk1",0.3,"ui_open"),("desk2",0.6,"ui_open2"),("desk3",0.9,"ui_open3"),("typing",1.3,"typing"),("alert",2.8,"glitch"),("agent1",3.2,"holo"),("agent2",3.55,"holo2"),("agent3",3.9,"holo3"),("hub",4.5,"power_up"),("link",5.0,"data_link"),("title",4.3,"confirm")),
S("content",6.6,"zoom",("title",0.3,"interface"),("click",1.1,"click"),("img1",1.55,"pop1"),("img2",1.9,"pop2"),("img3",2.25,"pop3"),("img4",2.6,"pop4"),("banner",3.2,"assemble"),("text",4.0,"typing_fast"),("ready",5.7,"success")),
S("publish",5.4,"slice",("title",0.25,"sweep2"),("card1",0.9,"send1"),("card2",1.6,"send2"),("card3",2.3,"send3"),("click",3.0,"click_soft"),("likes",3.4,"sparkle"),("all",4.3,"confirm2")),
S("chat",7.2,"sweep",("title",0.2,"ui_slide"),("msg1",0.8,"msg_in"),("analyze",1.6,"analyze"),("typing",2.8,"keys_soft"),("reply",3.7,"msg_out"),("msg2",4.6,"msg_in2"),("reply2",5.7,"msg_out2"),("done",6.3,"chime")),
S("orders",8.4,"iris",("order",0.3,"notify2"),("title",0.7,"impact_mid"),("arm",1.6,"servo"),("pick",2.6,"clamp"),("conveyor",3.2,"conveyor"),("scan",4.2,"laser"),("pack",5.0,"thud"),("truck",6.0,"engine"),("sent",7.3,"confirm3")),
S("web",7.2,"cube",("title",0.25,"interface2"),("wire",0.6,"blueprint"),("menu",1.3,"snap1"),("banner",2.0,"snap2"),("cards",2.7,"snap3"),("theme",3.8,"morph"),("checkout",4.8,"ui_slide2"),("click",5.8,"click_heavy"),("ok",6.2,"success2")),
S("extras",10.5,"glitch2",("e0",0.0,"x_edu"),("e1",1.5,"x_home"),("e2",3.0,"x_plane"),("e3",4.5,"x_barcode"),("e4",6.0,"x_paper"),("e5",7.5,"x_db"),("e6",9.0,"x_play")),
S("finale",7.4,"flash",("pull",0.05,"whoosh_big"),("net",1.0,"network"),("core",2.0,"power_core"),("line1",2.4,"impact_final"),("line2",3.9,"confirm4"),("cta",5.2,"ui_cta"),("off",6.9,"shutdown")),
]
json.dump({"fps":60,"scenes":scenes},open("src/timing.json","w"),indent=1)
print(sum(s["dur"] for s in scenes))
