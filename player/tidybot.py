def play(call):
    def act(t,**kw):
        return call({"tool":t,"args":{"camera":"wrist",**kw}})
    act("observe")
    act("gripper",closed=False)
    act("mast",x_m=.38,y_m=0.,z_m=1.29,mode="lift")
    act("drive",x_m=-.76,y_m=-4.28,camera="base")
    for x,z in [(-.30,1.29),(-.40,1.29),(-.50,1.29),(-.60,1.29),(-.64,1.25),(-.64,1.18),(-.48,1.15),(-.48,1.05),(-.42,.96),(-.40,.86)]:
        act("mast",x_m=x,y_m=0.,z_m=z,mode="reach")
