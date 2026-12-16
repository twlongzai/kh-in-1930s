"""Two-storey Takao shophouses. Facade at y=0 looking south, z=0 street level."""
from math import sin, cos, pi
from random import Random
import roofscape
import stall_goods
from geo import box, beam, rod, ell, quad, tri, sign

_TILES = ('414547','4c4b46','565857','4a4c4e','545252','414647')
_WOODS = ('573a2a','69442f','483a2f','4f3c2a','4e3529','543527','60402c')
_WASH = ('d5cab1','cfc2a4','c6c6b9','c0ae92','d2c8b6','c0b99c','acc0b9')
_BRICK = ('ad5c44','a75b42','9e533e','a15239','b1674d','a05b48')
_PAINT = ('2e463f','38424b','74342a','48362c','293537','243136','544336')
_CLOTH = ('81503d','48565e','7c4134','977441','475750','54423c','354359')
_IRON = '4a4841'
_STONE = '82786b'
_WHITE = 'e8dfc7'
# Use trades only. No directories establish proprietors at these model addresses.
_NAMES = ('海陸運送','米穀商','時計店','御菓子司','製茶舗','乾物商','履物店','洋服店',
          '果物問屋','旅館','呉服店','文房具','寫眞館','藥房','理髮店','洋品店',
          '鮮魚商','自轉車店','食堂','酒店','珈琲店','青果店','書店','回漕店',
          '陶器店','綿布商','旅人宿','旅客案内','竹細工','製材所','金物店','食料品')

def _b(x,y,z,w,d,h,c,m='wood',a=0):
    box((x,y,z),(w,d,h),c,m,a)

def _arch(x,y,z,r,rise,d,th,clr,wall,mat):
    """Segmental arch with actual intrados and separate stone archivolt."""
    top=z+rise+th+.03
    def pt(t,dy=0,dr=0):
        return (x+(r+dr)*sin(t),y+dy,z+(rise+dr)*cos(t))
    for i in range(16):
        a,b=-pi*.5+i*pi/16,-pi*.5+(i+1)*pi/16
        p,q=pt(a),pt(b)
        quad(p,q,(q[0],y,top),(p[0],y,top),wall,mat)
        quad(p,pt(a,d),pt(b,d),q,wall,mat)
        quad(pt(a,d),(p[0],y+d,top),(q[0],y+d,top),pt(b,d),wall,mat)
        quad(pt(a,-.045),pt(b,-.045),pt(b,-.045,th),pt(a,-.045,th),clr,'stone')
        quad(p,pt(a,-.045),pt(b,-.045),q,clr,'stone')
        quad(pt(a,-.045,th),pt(b,-.045,th),pt(b,0,th),pt(a,0,th),clr,'stone')
    _b(x,y-.041,z+rise+.04,th*1.32,.13,th+.112,clr,'stone')

def _roof(w,z,rng,timber,wall,mat,seed,row):
    eave = -.64 if timber else .16
    back = rng.uniform(11.22,11.60)
    crest = rng.uniform(4.85,6.35)
    high = z + rng.uniform(1.22,1.75)
    tile=rng.choice(_TILES)
    edge=rng.choice(_WOODS)
    patina=Random(193006+seed)
    if row:
        crest,high=5.42,z+1.62
        tile={5:'575554',8:'51504f',0:'4a4b4b',1:'52514f',15:'565653',24:'504f4e'}[seed]
    elif seed in (35,37,41,49,53,55,72,85,87):
        tile=patina.choice(('715545','685244','685446','5f5048'))
    if not row:
        # Vary the depth of the rear slope, not the position of the street
        # front. Keep a run of party walls at parapet height in the brick row.
        crest+=patina.uniform(-.55,.52)
        high+=patina.uniform(-.22,.39)
        if seed in (18,20,23,25,35,39,52,57,73,84,86,88,13):
            side=patina.choice((-1,1))
            x=side*(w/2-.102)
            for y in (eave,back):
                beam((x,y,z+.145),(x,crest,high+.17),.173,.45,wall,mat)
                beam((x,y,z+.384),(x,crest,high+.405),.225,.066,'898074','stone')
    a=w/2-.012
    for s in [-1,1]:
        x=s*(a-.009)
        tri((x,0,z-.05),(x,crest,high),(x,11.2,z-.05),wall,mat)
        for y in (0,11.2):
            beam((x,y,z-.04),(x,crest,high+.025),.11,.14,tile,'roof')
        for j in range(4):
            _b(x,crest-.51+j*.33,z+.48,.029,.145,.46,'4b4841','dark')
    for y in (eave,back):
        roofscape.slope(a,y,z,crest,high,tile,patina)
        _b(0,y,z-.078,w-.02,.139,.178,edge)
        _b(0,y-.065,z-.005,w-.02,.09,.061,tile,'roof')
        if y<0:
            for j in range(11):
                x=(j-5)*(w-.44)/10
                beam((x,y+.07,z-.1),(x,.12,z+.075),.098,.14,edge)
    roofscape.shop_cap(a,crest,high,tile,patina)
    if row and seed in (0,5,15):
        # Shallow party-wall capping above a shared uninterrupted ridge.
        x=-a+.067
        for y in (eave,back):
            beam((x,y,z+.101),(x,crest,high+.134),.141,.174,'807365','stone')
            beam((x,y,z+.193),(x,crest,high+.223),.198,.057,'948779','stone')
    if rng.random()<.38:
        # Small stepped flue on rear slope.
        x,y=w*rng.uniform(-.31,.31),back-2.1
        _b(x,y,z+.61,.43,.48,1.44,'9a604f','brick')
        _b(x,y,z+1.34,.53,.57,.091,'8c8372','concrete')
        _b(x,y,z+1.388,.274,.303,.009,'413c36','dark')
        for k in (-1,1):
            _b(x+k*.19,y,z+1.427,.099,.49,.082,'74665a','brick')
            _b(x,y+k*.208,z+1.427,.281,.082,.082,'78685a','brick')
        _b(x,y,z+1.389,.25,.295,.01,'342f2b','dark')

def _window(x,w,h,z,y,wood,cut,arched,rng,guard):
    """Sash window with a recessed frame, shadow gap and projecting sill."""
    b=z-h/2
    t=z+h/2
    _b(x,y+.088,z,w+.03,.09,h+.035,'211c19','dark')
    c=rng.choice(('384442','39433f','283532','465555','515848','3c4544'))
    if rng.random()<.25:
        c=rng.choice(('8b8271','b7ad90','9e947c','645748'))
    _b(x,y+.036,z,w-.07,.021,h-.095,c,'glass')
    for side in (-1,1):
        _b(x+side*(w*.5-.031),y-.013,z,.068,.112,h,wood)
    # 1929 Xinle St. record: vertically sliding timber sashes.
    # The two meeting rails overlap in depth instead of a single fixed grid.
    for zz in (b,t):
        _b(x,y-.021,zz,w,.114,.06,wood)
    _b(x,y-.024,z+.043,w-.082,.048,.067,wood)
    _b(x,y-.082,z+.008,w-.082,.06,.071,wood)
    for s in (-1,1):
        _b(x+s*(w*.5-.089),y-.082,(b+z)/2,.052,.061,h*.5,wood)
    bars=rng.choice((1,1,2))
    for j in range(bars):
        _b(x+w*((j+1)/(bars+1)-.5),y-.016,z,.029,.059,h,wood)
    for zz in (z+.28*h,z-.24*h):
        _b(x,y-.018,zz,w,.051,.023,wood)
    _b(x,y-.127,b-.068,w+.24,.4,.12,cut,'stone')
    _b(x,y-.089,b-.16,w+.111,.246,.074,cut,'stone')
    if arched:
        top=.22*w
        for j in range(12):
            a,b1=pi*j/12,pi*(j+1)/12
            def p(v):
                return (x+cos(v)*w*.5,y+.026,t+sin(v)*top)
            tri((x,y+.026,t),p(a),p(b1),c,'glass')
            if j in (3,6,9):
                beam((x,y+.009,t),p(a),.025,.032,wood)
        _arch(x,y-.156,t,w*.5,top,.13,.104,cut,cut,'plaster')
    else:
        _b(x,y-.106,t+.097,w+.232,.264,.143,cut,'stone')
    if guard:
        # Wrought window rail, returned to the wall at each end.
        for zz in (z-.249,b+.061):
            _b(x,y-.314,zz,w+.18,.052,.043,_IRON,'metal')
            for s in (-1,1):
                _b(x+s*(w*.5+.077),y-.158,zz,.036,.338,.039,_IRON,'metal')
        for i in range(8):
            _b(x+(i-3.5)*(w+.122)/7,y-.31,(z-.188+b)*.5,.019,.02,h*.5-.31,_IRON,'metal')
    if rng.random()<.24:
        drop=rng.uniform(.42,h-.14)
        _b(x,y-.111,t-drop*.5,w-.034,.029,drop,'ab8753','straw')
        for j in range(1,int(drop/.068)):
            _b(x,y-.13,t-j*.068,w-.042,.013,.012,'8f734b','straw')
        _b(x,y-.129,t-drop,w,.055,.041,'735233')
        for s in (-.38,.38):
            _b(x+s*w,y-.138,t-drop*.5,.014,.012,drop,'5c4f3b','fabric')

def _quay_windows(seed,w,f,z,wood,mat):
    """Upper rooms looking over the service yards. Preserve the street RNG."""
    fit=Random(90741+seed*251)
    room=fit.choice(('pair','sliding','triple','pair','wide','stagger'))
    n=3 if room=='triple' else 1 if room=='wide' else 2
    gap=fit.uniform(.366,.464)*w/n
    rise=z-f
    high=min(1.78,fit.uniform(.407,.617)*rise)
    centre=f+rise*fit.uniform(.469,.573)
    base=centre-high*.5
    tip=base+high
    rail=fit.random()<.31
    lintel=fit.choice(('957b64','806c57','958777','a99885')) if mat=='brick' else wood
    coat=fit.choice(('614937','6a5947','545245','695541','594839','634e3a'))
    if room in ('sliding','wide'):
        _b(0,11.303,tip+.127,w*.867,.46,.111,wood)
        for x in (-w*.363,0.,w*.363):
            beam((x,11.212,tip-.305),(x,11.482,tip+.104),.064,.067,wood,'wood')
    for j in range(n):
        a=(2*j+1-n)*gap
        width=fit.uniform(.481,.632)*w/n
        if room=='stagger' and j==0:width*=.69
        panes=2 if n==3 else 4 if room=='sliding' else 6 if n==1 else fit.choice((2,3))
        glass=fit.choice(('394240','3d423f','433f38','2f3535','414c49','323634'))
        _b(a,11.218,centre,width+.061,.075,high+.048,wood)
        _b(a,11.262,centre,width-.034,.041,high-.054,glass,'glass')
        for k in range(panes+1):
            x=a+(k/panes-.5)*width
            _b(x,11.295,centre,.056 if k in (0,panes) else .038,.078,high,wood)
        for zz in ((.26,.62,.84) if room=='sliding' else (.67,) if n==3 else (.37,.78)):
            _b(a,11.289,base+high*zz,width,.056,.036,wood)
        for dz in (base-.042,tip+.021):
            _b(a,11.232,dz,width+.174,.268,.091,lintel)
        state=fit.random()
        side=-1 if fit.random()<.5 else 1
        if state<.32:
            # Light leaks between the individual reeds. A rolled bottom
            # edge and both draw cords sit clear of the sash underneath.
            drop=fit.uniform(.19,.96)*high
            shade=fit.choice(('9c835e','8f7957','938060','927658','82755a'))
            count=max(5,round(drop/.048))
            for k in range(count):
                _b(a,11.371+.039*k/count,tip-drop*(k+.5)/count,width+.04,.012,drop/count-.003,
                   roofscape.tone(shade,fit.uniform(-7,7)),'wood')
            for x in (a-width*.35,a+width*.35):
                rod((x,11.39,tip+.03),(x,11.428,tip-drop-.052),.008,'4a3927','wood',5)
            rod((a-width*.53,11.412,tip-drop),(a+width*.53,11.412,tip-drop),.038,wood,'wood',9)
        elif state<.62:
            # Sliding storm shutters in the exterior timber channels.
            frac=fit.choice((.38,.50,.67,.98))
            sw=width*frac
            middle=a+side*(width-sw)/2
            count=max(3,round(sw/.148))
            for k in range(count):
                _b(middle+sw*((k+.5)/count-.5),11.365,centre,sw/count-.008,.059,high-.044,
                   roofscape.tone(coat,fit.uniform(-9,10)))
            for sg in (-1,1):
                _b(middle+sg*(sw/2-.032),11.406,centre,.052,.062,high-.024,wood)
                _b(middle,11.414,centre+.314*high*sg,sw,.057,.083,wood)
        if rail:
            for dx in (-.54,.54):
                _b(a+dx*width,11.397,base+.117,.046,.427,.043,_IRON,'metal')
            for h in (.128,.497):
                _b(a,11.59,base+h,width*1.117,.049,.041,_IRON,'metal')
            for k in range(9):
                _b(a+width*(k-4)*.134,11.595,base+.318,.022,.027,.398,_IRON,'metal')
    if fit.random()<.47:
        # Timber vent above the upper rooms, below the eave.
        above=(tip+z)/2
        if z-tip>.45:
            _b(0,11.256,above,w*.608,.143,.189,'373632','dark')
            for k in range(3):
                _b(0,11.35,above+(k-1)*.068,w*.633,.094,.035,coat)


def _upper(w,z,f,style,wall,mat,cut,wood,rng,seed):
    timber=style==3
    arcade=style==4
    y=.84 if arcade else .14
    h=z-f
    # Side walls above the continuous pedestrian passage.
    for s in (-1,1):
        _b(s*(w/2-.087),5.595,f+h/2,.17,11.19,h,wall,mat)
    _b(0,11.08,f+h*.5,w-.2,.22,h,wall,mat)
    _quay_windows(seed,w,f,z,wood,mat)
    _b(0,y+.2,f+h*.5,w-.035,.23,h,wall,mat)
    n=4 if timber else (2 if style in (2,4) else 3)
    bay=(w-.37)/n
    ww=bay*(.9 if timber else .714)
    wh=h*(.61 if timber or arcade else .533)
    cz=f+h*(.52 if style!=1 else .485)
    arched=style==1
    guard=style in (0,2) and rng.random()<.55
    for i in range(n):
        x=(i-(n-1)/2)*bay
        _window(x,ww,wh,cz,y,wood,cut,arched,rng,guard)
        if style in (0,1,2):
            _b(x,-.012,f+.333,ww+.06,.124,.44,cut,'plaster')
            _b(x,-.077,f+.333,ww-.082,.023,.308,wall,mat)
            if style==1:
                _b(x,-.11,f+.333,.215,.081,.216,cut,'stone')
        if timber:
            for j in range(5):
                _b(x,y-.104,f+.12+j*.097,bay-.012,.112,.092,wood)
    for i in range(n+1):
        x=(i-n/2)*bay
        if timber:
            _b(x,-.012,f+h/2,.13,.26,h,wood)
        else:
            _b(x,-.014,f+h/2,.257,.259,h,cut,'plaster')
            _b(x,-.152,f+h/2,.124,.045,h-.71,wall if style!=4 else cut,mat)
            for zz,ht,depth in [(f+.168,.332,.31),(z-.326,.189,.359),(z-.159,.138,.423)]:
                _b(x,-.02,zz,.349,depth,ht,cut,'stone')
    if timber:
        for zz in (f+.079,z-.197,z-.495):
            _b(0,-.032,zz,w,.19,.128,wood)
        return
    if arcade:
        _b(0,-.014,f+.168,w,.24,.33,cut,'stone')
        _b(0,-.035,f+.9,w,.30,.115,cut,'stone')
        for i in range(20):
            x=(i-9.5)*(w-.53)/19
            rod((x,0,f+.268),(x,0,f+.87),.069,cut,'stone',6,.047)
    for dz,d,hgt in ((-.103,.37,.185),(.045,.503,.106),(.135,.56,.08)):
        _b(0,-.038,z+dz,w,d,hgt,cut,'stone')
    p=rng.uniform(.29,.63)
    _b(0,.016,z+.161+p/2,w,.267,p,wall,mat)
    _b(0,0,z+.177+p,w,.355,.099,cut,'stone')
    for x in (-w*.5+.185,w*.5-.185):
        _b(x,-.012,z+.18+p/2,.344,.37,p+.145,cut,'stone')
        _b(x,-.012,z+p+.289,.366,.395,.073,cut,'stone')
    if style in (0,1,4):
        raised=.42 if style==1 else .285
        span=w*rng.uniform(.30,.50)
        _b(0,-.013,z+p+.16,span,.39,raised*2,cut,'plaster')
        _b(0,-.215,z+p+.153,span-.162,.029,raised*2-.143,wall,mat)
        _b(0,-.02,z+p+.16+raised,span+.172,.48,.119,cut,'stone')
        if style==1:
            rod((0,-.207,z+p+.16),(0,-.26,z+p+.16),.296,cut,'stone',16)
            rod((0,-.26,z+p+.16),(0,-.275,z+p+.16),.193,wood,'wood',16)
            for k in range(4):
                a=k*pi/4
                beam((-.189*cos(a),-.294,z+p+.16-.189*sin(a)),(.189*cos(a),-.294,z+p+.16+.189*sin(a)),.023,.024,cut,'stone')
        # Leave the flat recessed panel plain. The comparison row with
        # geometric friezes in Shinhamacho dates to 1933.

def _arcade(w,f,style,wall,mat,cut,wood,rng):
    """Two square half-piers per lot, leaving a covered walkway across boundaries."""
    timber=style==3
    _b(0,5.46,.04,w,11.45,.16,rng.choice(('92887b','ab9e88','a19988','888273')),'stone')
    _b(0,-.269,.02,w,.092,.197,_STONE,'stone')
    # Each tile has real edges. Near-coplanar painted lines had shimmered on motion.
    _b(0,1.106,.121,w-.002,2.623,.013,'958774','concrete')
    for j in range(6):
        for i in range(12):
            tint=('a79b84','ab9c85','aa9f90','b2a18c')[(i*i+3*j+i*j)%4]
            _b(w*((i+.5)/12-.5),j*.439+.01,.121,w/12-.008,.431,.018,tint,'concrete')
    _b(0,5.50,f-.123,w,11.37,.244,'997f65' if timber else cut,'wood' if timber else 'plaster')
    # Store shell and visible rear partition, leaving a genuine open passage.
    for s in (-1,1):
        _b(s*(w*.5-.089),6.815,f/2,.171,8.71,f,wall,mat)
        # Bring the party-wall returns up to the shopfront, clear of the
        # public passage. Where the upper wall is fair-faced, expose its brick.
        if mat=='brick' and style!=5:
            x=s*(w*.5-.122)
            _b(x,2.411,f*.5,.239,.27,f-.047,wall,mat)
            _b(x,2.389,.321,.244,.319,.382,_STONE,'stone')
    _b(0,11.073,f/2,w-.35,.19,f,wall,mat)
    _b(0,7.64,1.72,w-.312,.084,3.42,'bb9b76','plaster')
    for i in (-1,1):
        _b(i*1.37,7.572,1.952,1.18,.068,1.706,'d7caab','fabric')
        for j in range(5):
            _b(i*1.37+(j-2)*.292,7.528,1.952,.028,.039,1.707,'846549')
        for j in range(6):
            _b(i*1.37,7.53,1.117+j*.334,1.187,.04,.024,'846549')
    _b(0,7.592,1.223,1.46,.04,2.26,'201e1b','dark')
    _b(0,6.67,.143,w-.23,8.53,.05,'786352')
    for j in range(4):
        _b(0,.23+j*.66,f-.292,w,.13,.13,wood)
    col=wood if timber else cut
    cm='wood' if timber else 'stone'
    if style==5:
        # A shop row shares one round post per lot boundary, as in the postcard.
        _b(0,-.039,f-.322,w,.517,.707,cut,'concrete')
        _b(0,-.033,f-.688,w,.548,.06,'bbb29c','stone')
        return 1
    for s in (-1,1):
        x=s*(w/2-.164)
        _b(x,0,.192,.317,.563,.214,_STONE,'stone')
        _b(x,0,.508,.284,.481,.446,'736e65','stone')
        _b(x,0,.784,.308,.533,.105,cut,'stone')
        if style==4:
            rod((x,0,.84),(x,0,f-.636),.14,col,cm,14,.123)
        else:
            _b(x,0,f/2+.09,.215 if timber else .277,.34 if timber else .449,f-1.36,col,cm)
            if style==1:
                for j in range(7):
                    _b(x,-.231,.9+j*.25,.245,.033,.222,wall,mat)
        for dz,d,ht in ((-.741,.463,.116),(-.635,.484,.14),(-.51,.553,.112)):
            _b(x,0,f+dz,.32,d,ht,col,cm)
    _b(0,-.04,f-.362,w,.434,.5,wall if not timber else wood,mat if not timber else 'wood')
    _b(0,-.064,f-.575,w,.49,.096,col,cm)
    _b(0,-.033,f-.087,w,.546,.138,col,cm)
    if style in (1,4):
        _arch(0,-.217,f-1.09,w*.5-.291,.5,.414,.112,cut,wall,mat)
    elif style in (2,3):
        for s in (-1,1):
            beam((s*(w/2-.204),0,f-1.22),(s*(w/2-.958),0,f-.517),.165,.155,col,cm)
    # Braced downpipe at one end continuing to the stone base.
    s=rng.choice((-1,1))
    x=s*(w/2-.118)
    y=-.347
    rod((x,y,.277),(x,y,f-.081),.048,'5f594c','metal',22)
    from outlet import elbow
    elbow(x,y,.292,-.132,-.122,.046,'5f594c',lambda face,c:quad(*face,c,'metal'))
    for z in (.52,1.64,f-.845):
        _b(x,y+.08,z,.127,.153,.042,'4c483e','metal')
    return s

def _store(w,f,wood,rng,theme):
    opening=w-.53
    _b(0,2.489,f-.414,opening,.12,.427,'725339')
    _b(0,2.5,2.74,opening,.06,.52,'40433d','glass')
    for z in (.206,2.48,2.996):
        _b(0,2.42,z,opening,.132,.108,wood)
    for i in range(19):
        _b((i/18-.5)*opening,2.443,2.734,.031,.066,.452,wood)
    for i in (-.5,-.165,.165,.5):
        _b(i*opening,2.462,1.348,.104,.17,2.327,wood)
    for s in (-1,1):
        x=s*opening/3
        bw=opening*.33-.056
        _b(x,2.497,.485,bw,.082,.454,wood)
        if rng.random()<.36:
            for j in range(11):
                _b(x+(j-5)*bw/11,2.47,1.531,bw/11-.012,.11,1.862,wood)
            for h in (.804,1.911):
                _b(x,2.423,h,bw,.071,.09,'835639')
        else:
            _b(x,2.49,1.49,bw,.036,1.67,rng.choice(('364039','3b3d35','313d39','4e5248')),'glass')
            for j in range(4):
                _b(x+(j-1.5)*bw*.22,2.421,1.503,.034,.069,1.81,wood)
            for h in (.71,1.793,2.364):
                _b(x,2.407,h,bw,.093,.059,wood)
            _b(x,2.347,.752,bw+.054,.273,.068,'825f42')
        # Shelved goods set back inside the open central bay.
        for z in (.723,1.25,1.82,2.39):
            _b(s*.99,5.98,z,1.94,.485,.061,'715039')
            for k in range(6):
                h=rng.uniform(.155,.4)
                _b(s*(.2+.318*k),5.899,z+.032+h/2,.269,.275,h,rng.choice(('9d754a','e2ce98','91695a','c2b399','5f4932')),'fabric')
    _b(-.783,4.173,.594,2.18,.69,.88,'573e2d')
    _b(-.783,4.173,1.055,2.285,.738,.061,'936749')
    if theme in (1,2):
        # Split noren panels with a slight independent curl along each hem.
        span=opening*.50
        c=rng.choice(_CLOTH)
        rod((-span*.54,2.19,2.536),(span*.54,2.19,2.536),.026,'9a7958','wood',7)
        for s in (-1,1):
            rod((s*span*.49,2.19,2.536),(s*span*.49,2.45,2.58),.019,_IRON,'metal',5)
        for i in range(5):
            x=(i-2)*span/5
            drop=rng.uniform(.55,.61)
            for j in range(6):
                xx=x+span*(j-3)/30
                def pt(t,l):
                    return (xx+t*span/30-(.011 if j+t==6 else 0),2.19+l*(.042*sin(i*4+(j+t)*1.7)-.04),2.53-l*drop)
                for t,l,col in ((0,.83,c),(.83,.865,'cfbd91'),(.865,1,c)):
                    quad(pt(0,l),pt(1,l),pt(1,t),pt(0,t),col,'fabric')
    # Sheltered pendant shade and suspension cord.
    xx=rng.choice((-.67,0,.67))
    rod((xx,1.388,f-.19),(xx,1.388,2.816),.009,_IRON,'metal',5)
    for (z,r),(top,taper) in zip(((2.804,.172),(2.813,.171),(2.822,.154),(2.855,.082),(2.894,.046)),
                                      ((2.813,.171),(2.822,.154),(2.855,.082),(2.894,.046),(2.927,.036))):
        rod((xx,1.388,z),(xx,1.388,top),r,'435247','metal',32,taper)
    rod((xx,1.388,2.786),(xx,1.388,2.858),.039,'a98e6f','metal',22)
    ell((xx,1.388,2.751),(.07,.07,.093),'e1dac6','glass',28)

def _goods(w,rng,theme,trade):
    """Street display below the porch. Bags, a produce stand, ceramic stock or boxes."""
    s=rng.choice((-1,1))
    x=s*(w*.5-1.16)
    # Keep a continuous path alongside the goods, including paired sacks.
    y=2.037 if theme==0 else 1.97
    if theme==0:
        for k in range(4):
            xx=x+.50*(k%2)-.25
            yy=y-(k//2)*.446
            h=rng.uniform(.49,.71)
            ell((xx,yy,.125+h*.48),(.248,.22,h*.57),'b29b6c','straw',9)
            rod((xx,yy,.13+h*.79),(xx+.023,yy,.134+h*1.09),.119,'c2ac7a','straw',8,.066)
            rod((xx,yy,.132+h),(xx,yy,.16+h),.092,'775733','wood',7)
        return
    if theme==1:
        for i in range(3):
            xx=x+(i-1)*.446
            h=rng.uniform(.41,.655)
            c=rng.choice(('554031','3e3329','835b43'))
            stall_goods.jar(xx,y,.13,h*.928,c,i+int(w*100))
        return
    for i in (-1,1):
        for j in (-1,1):
            _b(x+i*.593,y+j*.207,.425,.07,.072,.615,'78502f')
    _b(x,y,.74,1.356,.568,.086,'976943')
    if trade in ('洋服店','呉服店','綿布商','洋品店'):
        # Stacked bolts laid across a tailor's display counter.
        for i in range(5):
            for j in range(3-i//2):
                c=rng.choice(('a78366','797365','525f65','b3a178','8c5341','e0d6ba'))
                xx=x+(i-2)*.251+rng.uniform(-.028,.028)
                yy=y+rng.uniform(-.058,.058)
                zz=.876+j*.18
                # Keep the same stock and random sequence. The columns
                # sit on the cloth below, not on the projecting cores.
                xx=x+(i-2)*.222+(xx-x-(i-2)*.251)*.17
                stall_goods.bolt(xx,yy,zz-.005,c,round(yy*1000)+i*37+j*199,
                                 display=(j==2-i//2),bound=(i+j)%3==2)
        return
    if trade in ('書店','文房具','寫眞館','履物店'):
        for i in range(4):
            xx=x+(i-1.5)*.313
            for j in range(rng.randint(3,8)):
                a=rng.uniform(-.124,.171)
                _b(xx,y,.793+j*.038,.261,.37,.044,'d2b98f','fabric',a)
                _b(xx,y,.82+j*.038,.278,.379,.015,rng.choice(_PAINT),'fabric',a)
        return
    if trade in ('籐細工','竹細工'):
        for j in (-1,0,1):
            xx=x+.41*j
            levels=3 if not j else 2
            for k in range(levels):
                radius=.193-.004*k
                stall_goods.wicker(xx,y,.788+.092*k,.116,radius,.202,26+k+10*j,
                                    handle=(k==levels-1))
        return
    if trade=='金物店':
        for i in range(4):
            xx=x+(i-1.5)*.306
            h=.997+.045*sin(i*6.78)
            rod((xx,y,.777),(xx,y,h),.1,'847567','metal',12,.14)
            rod((xx,y,h),(xx,y,h+.017),.152,'a99069','metal',12)
            rod((xx,y,h+.014),(xx,y,h+.067),.142,'9b937d','metal',12,.048)
            ell((xx,y,h+.084),(.044,.03,.029),'4b4036','wood',7)
        return
    for i in range(2):
        xx=x+(i-.5)*.654
        h=.159 if theme==2 else rng.choice((.31,.409))
        for j in (-1,1):
            _b(xx+j*.295,y,.773+h/2,.034,.53,h,'a97845')
            for k in range(3):
                _b(xx,y+j*.248,.776+h*(k+.5)/3,.589,.04,h/3-.017,'ae8458')
        if theme==2:
            c=rng.choice(('a47728','b68d3a','bd652d','718342','899955'))
            for j in range(4):
                for k in range(3):
                    r=rng.uniform(.062,.076)
                    wave=rng.uniform(-.02,.01)
                    phase=13.45*j+4.9*k+r*785+11.*xx
                    col=stall_goods.tint(c,1.+.136*sin(phase)+.055*cos(phase*2.7))
                    stall_goods.citrus(xx+(j-1.5)*.134+.009*sin(phase),
                                      y+(k-1)*.147+.011*cos(phase),
                                      .905+.88*r+wave,r*.951,col,phase,cos(phase)>.035)
        else:
            _b(xx,y,.775+h,.57,.484,.041,'906d45')
            _b(xx,y-.271,.778+h*.47,.141,.009,.098,'d4bf9f','fabric')
            for j in (-1,1):
                _b(xx+j*.174,y-.274,.779+h*.5,.024,.012,h,'6b573e','metal')

def _awning(w,f,rng):
    """Sagged cloth over projecting iron stays, modelled on both axes."""
    span=w-rng.uniform(.88,1.15)
    depth=rng.uniform(.66,1.12)
    mount=f-.526
    drop=rng.uniform(.42,.646)
    c=rng.choice(_CLOTH)
    trim=rng.choice(('ddcda4','c5af87',c))
    rng.random()  # Preserve the draw used for the unverified stripe pattern.
    stall_goods.canopy(span,depth,mount,drop,c,trim,_IRON)

def _lettering(w,f,rng,title,side,blade,facade):
    col=rng.choice(_PAINT)
    bg,fg=rng.choice((('e7d9b5',col),('d7c9a7','342b21'),(col,'efdcac'),('40312a','dfc892')))
    x=side*(w/2-.31)
    if blade:
        h=min(.389*len(title)+.193,2.5)
        z=f+.49
        y=-.827
        width=.512
        for dz in (-h*.36,h*.36):
            _b(x,-.447,z+dz,.064,.713,.058,_IRON,'metal')
            _b(x,-.195,z+dz,.128,.242,.146,_IRON,'metal')
        _b(x,y,z,.132,width+.065,h+.079,'4c3a29')
        for s in (-1,1):
            sign((x+s*.071,y,z),width,h,title,fg,bg,vertical=True,rot=s*pi/2)
    elif not facade:
        h=min(1.635,.32*len(title)+.12)
        x=side*(w/2-.168)
        for dz in (-h*.354,h*.354):
            _b(x,-.195,1.78+dz,.197,.155,.057,'534433','metal')
        _b(x,-.266,1.78,.322,.054,h+.084,'72523a')
        sign((x,-.299,1.78),.285,h,title,fg,bg,vertical=True)
    else:
        # One public-facing trade board, including under the shaded arcade.
        span=min(w-1.05,.481*len(title)+.386)
        _b(0,-.355,f-.265,span+.109,.097,.573,'674830')
        sign((0,-.409,f-.265),span,.482,title[::-1],fg,bg)

def _yamashita(seed,w,f,z,wall,cut,title,rng):
    """Postcard 2001.008.0567, half-bay rhythm of tall sashes and brick parapet piers."""
    for x in ((-w/2+.405,w/2) if seed==5 else (w/2-.405 if seed==24 else w/2,)):
        rod((x,0,-.026),(x,0,.124),.409,'8c8070','stone',48,.406)
        for a,b,r0,r1,c in ((.121,.231,.377,.377,'a79d88'),(.231,.619,.324,.317,'aaa08e'),(.619,.701,.348,.348,cut),(.701,f-.866,.304,.258,cut),(f-.866,f-.773,.289,.327,cut),(f-.773,f-.685,.352,.352,cut)):
            rod((x,0,a),(x,0,b),r0,c,'concrete',48,r1)
        _b(x,0,f-.696,.722,.689,.086,cut,'stone')
    for s in (-1,1):
        _b(s*(w*.5-.085),5.595,(z+f)/2,.162,11.19,z-f,wall,'brick')
        _b(s*w*.242,11.177,f+1.528,1.14,.068,1.735,'414744','glass')
        _b(s*w*.242,11.228,f+1.527,.081,.045,1.791,'493a2d')
    _b(0,11.033,(z+f)/2,w-.21,.237,z-f,wall,'brick')
    _b(0,-.021,(z+f)/2,w,.298,z-f,wall,'brick')
    _b(0,-.182,f+2.541,w,.036,.117,cut,'stone')
    pitch=w*.244
    for j in (-1,0,1):
        x=j*pitch
        width=pitch*.827
        low=f+.323
        high=z-.488
        h=high-low
        tint=rng.choice(('566467','394747','67716e','777260','5b6565'))
        _b(x,-.172,(low+high)/2,width,.058,h,'453328')
        _b(x,-.206,(low+high)/2,width-.118,.025,h-.116,tint,'glass')
        for k in (-.5,0,.5):
            _b(x+k*(width-.063),-.238,(low+high)/2,.054,.066,h,'4e3d2f')
        for k in range(7):
            _b(x,-.232,low+h*k/6,width,.062,.054 if k%3==0 else .022,'5e4e3d')
        _b(x,-.206,low-.04,width+.093,.196,.087,cut,'stone')
        _b(x,-.188,high+.086,pitch-.047,.124,.198,cut,'stone')
    _b(0,-.044,z+.07,w,.262,.185,cut,'stone')
    # The dark infill in the low parapet is reconstructed as a perforated balustrade.
    for side in (-1,1):
        x=side*w/4
        _b(x,-.067,z+.409,w*.5,.228,.063,cut,'stone')
        _b(x,-.073,z+.273,w*.5,.117,.246,'686157','metal')
        for k in range(13):
            _b(x+(k-6)*w*.034,-.147,z+.28,.029,.037,.226,'383b36','metal')
        _b(x+w*.25,-.106,z+.195,.237,.264,.593,wall,'brick')
    # NMTH 2001.008.0567: hardware on the beam and a projecting
    # craft board. Preserve their orientations, not conjectural duplicates.
    if seed not in (1,24):
        span=.453*len(title)+.176
        _b(0,-.341,f-.31,span+.084,.078,.473,'664a32')
        sign((0,-.388,f-.31),span,.393,title[::-1],'e4ce85','362f26')
    else:
        x=w*.5-.374
        h=.472*len(title)+.165
        y=-.79
        for zz in (f+.044,f+h-.36):
            _b(x,-.461,zz,.081,.708,.079,_IRON,'metal')
        _b(x,y,f+h*.5-.134,.131,.583,h+.117,'614835')
        for side in (-1,1):
            sign((x+side*.074,y,f+h*.5-.134),.513,h,title,'423c33','dad0b8',True,side*pi/2)

def shop(seed,width,district):
    """Build one row-house bay, with one local seed per lot. Dimensions in metres."""
    rng=Random(int(seed)*421+151 if district=='horie' else int(seed)*137+1931)
    w=float(width)
    south=district=='horie'
    style=rng.choice((0,0,1,2,2,3,3,4) if south else (0,0,1,1,1,2,3,4))
    row=not south and seed in (5,8,0,1,15,24)
    if row:
        style=5
    wood=rng.choice(_WOODS)
    cut=rng.choice(_WASH)
    exposed=style in (0,1) or (style==4 and rng.random()<.55)
    wall,mat=(rng.choice(_BRICK),'brick') if exposed else (rng.choice(_WASH),'plaster')
    f=rng.choice((3.57,3.65,3.75,3.81))
    z=f+rng.choice((3.02,3.19,3.23,3.392))
    if style==3:
        z-=.296
    if not row:
        z+=Random(193100+seed).uniform(-.33,.41)
    if row:
        f,z,wall,cut,mat=3.739,7.217,'a65440','d0c9b7','brick'
    index=int(seed)%len(_NAMES)
    trade=_NAMES[index]
    # Consume the former name draw to keep the same roofs, wares and colours.
    if len(trade)<4:
        rng.random()
    title=trade
    if not south and seed in (0,1):
        # The branch is attested in 1931. Use only the trade and the
        # clearly legible characters on the nearby vertical sign.
        title=('金物店','細工製造')[seed]
        trade='金物店' if seed==0 else '籐細工'
    theme=0 if trade in ('米穀商','乾物商','製茶舗') else 1 if trade in ('陶器店','酒店','食堂') else 2 if trade in ('果物問屋','青果店') else 3
    pipe=_arcade(w,f,style,wall,mat,cut,wood,rng)
    _roof(w,z,rng,style==3,wall,mat,seed,row)
    if south and (34<=seed<=41 or 49<=seed<=57 or 83<=seed<=89):
        roofscape.service_wing(w,seed)
    if row:
        _yamashita(seed,w,f,z,wall,cut,title,rng)
        _store(w,f,wood,rng,theme)
        if theme!=3 or seed in (0,1):
            _goods(w,rng,theme,trade)
        return
    _upper(w,z,f,style,wall,mat,cut,wood,rng,seed)
    _store(w,f,wood,rng,theme)
    awning=rng.random()<.33
    if awning:
        _awning(w,f,rng)
    if theme!=3 or trade in ('書店','洋服店','呉服店','綿布商','文房具') or rng.random()<.36:
        _goods(w,rng,theme,trade)
    blade=rng.random()<.39 and not awning
    _lettering(w,f,rng,title,-pipe,blade,not awning and (rng.random()<.59 or not blade))
