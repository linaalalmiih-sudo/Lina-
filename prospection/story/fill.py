"""Remplit le moteur scroll-story (noir-co.html) avec une config. import fill; fill.render(cfg) -> html"""
import html as H, json, os
TPL = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'noir-co.html'), encoding='utf-8').read()
e = lambda s: H.escape(str(s), quote=True)

PENCIL = '<svg viewBox="0 0 24 24" fill="none" stroke="#24160F" stroke-width="2" stroke-linejoin="round"><path d="M4 20h4L19 9l-4-4L4 16v4zM13.5 6.5l4 4"/></svg>'
CHEV = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M9 5l7 7-7 7"/></svg>'

# positions fixes du brief : (x, y, dot, mobile dot, t, mx, my)
S3POS = [(330, 196, (540, 322), (470, 600), 70, '27%', 0), (222, 398, (343, 478), (560, 630), 72, '27%', 64), (206, 648, (420, 616), (650, 655), 74, '27%', 128),
         (1012, 146, (798, 226), (850, 650), 76, '73%', 0), (1228, 356, (1040, 440), (960, 615), 78, '73%', 64), (1203, 638, (1024, 612), (1050, 575), 80, '73%', 128)]
S4POS = [(190, 222, (392, 214), (444, 244), 104, '27%', 0), (1226, 126, (1008, 168), (1012, 186), 106, '73%', 0)]


def render(c):
    tags_js, s3, s4 = [], '', ''
    for i, (lab, (x, y, d, md, t, mx, my)) in enumerate(zip(c['s3_tags'], S3POS)):
        s3 += f'<div class="tag pill ft" id="t3{i}" style="--x:{x};--y:{y};--mx:{mx};--my:{my}">{e(lab)}</div>'
        tags_js.append(dict(id=f't3{i}', sec='c3', t=t, dot=d, mdot=md))
    for i, (lab, (x, y, d, md, t, mx, my)) in enumerate(zip(c['s4_tags'], S4POS)):
        s4 += f'<div class="tag pill ft" id="t4{i}" style="--x:{x};--y:{y};--mx:{mx};--my:{my}">{e(lab)}</div>'
        tags_js.append(dict(id=f't4{i}', sec='c4', t=t, dot=d, mdot=md))
    s4 += f'<a class="tag pill by" id="t42" style="--x:166;--y:524;--mx:27%;--my:64" href="{e(c["cta3_url"])}"><em>{e(c["cta3"])}</em><b>{PENCIL}</b></a>'
    s4 += f'<a class="tag pill sm" id="t43" style="--x:1312;--y:716;--mx:73%;--my:64" href="{e(c["cta4_url"])}">{e(c["cta4"])}{CHEV}</a>'
    tags_js += [dict(id='t42', sec='c4', t=108), dict(id='t43', sec='c4', t=110)]
    menu = ''.join(f'<a href="{e(u)}">{e(l)}</a>' for l, u in c['menu'])
    rep = {k.upper(): e(v) for k, v in c.items() if isinstance(v, str)}
    rep.update({
        'S3_TAGS': s3, 'S4_TAGS': s4, 'TAGS_JS': json.dumps(tags_js), 'MENU': menu,
        'VIDEO_URL': json.dumps(c['video']), 'POSTER_URL': json.dumps(c['poster']), 'NFRAMES': str(c.get('nframes', 130)),
        'WARP': json.dumps(c.get('warp', [[0,7],[3,12],[11,14],[22,24],[24,26],[30,36],[42,41],[54,56],[58,61],[59,62],[71,95],[74,100],[83,107],[95,110],[108,126],[114,135],[127,141]])),
        'VMAP': json.dumps(c.get('vmap', [[7,1],[12,8],[14,20],[24,31],[26,32],[36,38],[41,51],[56,63],[61,66],[62,67],[95,75],[100,77],[107,85],[110,97],[126,110],[135,115],[141,129]])),
        'SEAMS': json.dumps(c.get('seams', [12, 37, 50, 74, 99, 112])),
    })
    out = TPL
    for kk in sorted(rep, key=len, reverse=True):
        out = out.replace('{{' + kk + '}}', rep[kk])
    assert '{{' not in out, [x for x in out.split('{{')[1:3]]
    return out


NOIR = dict(
    title='Noir & Co — Fudge House', brand='NOIR & CO', brand_sub='Fudge House',
    cream='#EFDFCD', panel='#75272F', cocoa='#3A1D11', berry='#4D181F', ink='#24160F', milk='#F7F2EA', tan='#AB7F56', gold='#B78D63', green='#2F412E',
    giant='FUDGE.', s1_over='Baked Daily', s1_h1a='Midnight', s1_h1b='Fudge', cta1='Order Now', cta1_url='#',
    l_init='V', l_rest='anilla', l_word1='Vanilla', l_word2='Bean', l_label='Real Vanilla', l_pill='Choose Flavor', l_t1='Classic', l_t2='Rich',
    r_init='S', r_rest='low', r_word1='Slow', r_word2='Churned', r_label='Extra Creamy', r_pill='Choose Style', r_t1='Light', r_t2='Indulgent', cta2_url='#',
    s3_tags=['Dark Cocoa', 'Warm Pour', 'Sea Salt', 'Hot Fudge', 'Brown Butter', 'Slow Drip'],
    s4_tags=['Fresh Raspberry', 'White Chocolate'], cta3='Build Yours', cta3_url='#', cta4='See Menu', cta4_url='#',
    nav1='Log In', nav1_url='#', nav2='Sign Up', nav2_url='#', chat_url='#', chat_label='Chat',
    menu=[('Menu', '#'), ('Bakery', '#'), ('Gifts', '#'), ('Visit', '#'), ('Log In', '#')],
    video='https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20261220_190106_71a79d2e-759d-47fb-8a04-43e10ca204bb.mp4',
    poster='https://images.higgs.ai/?default=1&output=webp&url=https%3A%2F%2Fd8j0ntlcm91z4.cloudfront.net%2Fuser_38xzZboKViGWJOttwIXH07lWA1P%2Fhf_20261220_164135_2869e5a5-f9b7-447d-a575-09a498f0ba5a.png&w=1920&q=85',
)

if __name__ == '__main__':
    d = os.path.dirname(os.path.abspath(__file__))
    open(os.path.join(d, 'demo-noir-co.html'), 'w', encoding='utf-8').write(render(NOIR))
    print('ok')
