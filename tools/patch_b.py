p='/workspace/nrv-directory/tools/build.py'; s=open(p).read()
a=s.index('    elif variant=="B":'); b=s.index('    else:\n        strip=')
new_b = r"""    elif variant=="B":
        if title_suffix:   # Draft 3 reference pitch keeps its Wikimedia stand-in gallery
            imgs = [("../images/%s.jpg" % p, "../images/%s-640.jpg" % p, "Placeholder photo: an NRV scene") for p in GALLERY_DEMO]
            side_note = "Photos are stand-ins. Owners could supply their own."
        else:
            imgs = [("../" + x, "../" + x, "") for x in l.get("photos", [])]
            if not imgs:
                imgs = [("../" + PLACEHOLDER, "../" + PLACEHOLDER, PLACEHOLDER_ALT)]
            side_note = "Have a photo of this business? It can be added later."
        many = len(imgs) > 1
        thumbs = ""
        if many:
            thumbs = '<div class="g-thumbs">' + "".join(
                '<button type="button" class="g-thumb%s" data-src="%s" data-alt="%s"><img src="%s" alt="%s" loading="lazy"></button>'
                % (" on" if i == 0 else "", a, esc(alt), t, esc(alt)) for i, (a, t, alt) in enumerate(imgs)) + '</div>'
        cap = ('<figcaption id="gcap">%s</figcaption>' % esc(imgs[0][2])) if (many and imgs[0][2]) else ''
        script = ""
        if many:
            script = ("<script>(function(){var m=document.getElementById('gmain'),c=document.getElementById('gcap');var bs=document.querySelectorAll('.g-thumb');"
                      "for(var i=0;i<bs.length;i++){bs[i].addEventListener('click',function(){for(var j=0;j<bs.length;j++)bs[j].classList.remove('on');this.classList.add('on');"
                      "m.src=this.getAttribute('data-src');m.alt=this.getAttribute('data-alt');if(c)c.textContent=this.getAttribute('data-alt');});}})();</script>")
        main_cls = "g-main placeholder" if imgs[0][2] == PLACEHOLDER_ALT else "g-main"
        body = '''<main class="wrap b-grid"><article class="paper">
<p class="eyebrow">%(sub)s</p><h1>%(name)s</h1><div class="badges">%(badges)s</div>
<figure class="%(mc)s"><img id="gmain" src="%(m0)s" alt="%(a0)s">%(cap)s</figure>
%(thumbs)s
<h2>About</h2><p class="lede">%(d)s</p><h2>Also listed as</h2>%(tags)s
</article>
<aside class="side paper"><h2>Details</h2>%(facts)s<p class="side-note">%(note)s</p></aside></main>
%(script)s''' % dict(sub=esc(sub), name=esc(name), badges=cat_badges(l), mc=main_cls, m0=imgs[0][0], a0=esc(imgs[0][2]), cap=cap,
                    thumbs=thumbs, d=esc(l["description"]), tags=tag_list(l), facts=facts_dl(l), note=side_note, script=script)
"""
s=s[:a]+new_b+s[b:]
s=s.replace('if abs_img: d["image"]=abs_img','if abs_img: d["image"]=abs_img')
open(p,'w').write(s)
