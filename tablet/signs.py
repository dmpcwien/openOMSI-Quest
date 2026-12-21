"""Original neighbourhood graphics, rendered once during export with ImageMagick."""
import subprocess
def generate(folder,textures):
    def draw(k,w,h,bg,art):
        textures[k]='Reklame'+str(k)
        subprocess.run(['convert','-size',f'{w}x{h}','xc:'+bg,'-font','DejaVu-Sans-Bold','-draw',art,'-depth','8','-type','TrueColor','BMP3:'+str(folder/(textures[k]+'.bmp'))],check=True)
    for i,(name,col,accent) in enumerate([
        ('BÄCKEREI','#832d26','#ffdb92'),('BLUMEN','#145947','#ffe9b0'),
        ('FOTO 10','#24354f','#f89959'),('KAFFEEHAUS','#482725','#ecbe7c'),
        ('OBST & GEMÜSE','#435125','#ffc648'),('RADWERK','#163d53','#71d2d7')]):
        draw(24+i,1024,128,col,f"""fill '{accent}' rectangle 0,7 1023,10 rectangle 0,117 1023,120
        circle 67,63 109,63 fill '{col}' font-size 43 text 36,79 '10'
        fill '#fff6e1' font-size 86 text 151,95 '{name}'""")
    for i,(bg,fg,accent,title,sub,place) in enumerate([
        ('#192246','#fff4da','#f35539','JAZZ','IM PARK','FAVORITEN'),
        ('#f5cb3a','#2c1833','#ed5947','KINO','AM ABEND','WIEN  X'),
        ('#005951','#fff3cc','#aacc50','GRÜN','IM GRÄTZL','PFLANZENTAUSCH'),
        ('#8d2040','#ffe3cc','#eb875c','TANZ','IM HOF','FREIER EINTRITT')]):
        draw(30+i,256,512,bg,f"""fill '{accent}' circle 126,254 242,254
        fill '{bg}' circle 126,254 198,254 fill '{fg}' circle 126,254 153,254
        font-size 68 text 12,79 '{title}' font-size 32 text 14,121 '{sub}'
        rectangle 13,401 241,404 font-size 22 text 13,445 '{place}' font-size 17 text 13,485 'KULTUR   /   1100 WIEN'""")
    for i,(bg,fg,title,sub) in enumerate([('#c03628','#fff7dd','SOMMERKINO','UNTER FREIEM HIMMEL'),('#173e58','#f7cf62','WIEN LIEST','BÜCHER IM GRÄTZL'),('#00685f','#fcdda1','MARKTTAG','FRISCH AUS DER REGION')]):
        draw(34+i,1024,256,bg,f"""fill '{fg}' circle 133,129 234,129
        fill '{bg}' polygon 82,78 191,129 82,180 fill '{fg}' font-size 96 text 267,132 '{title}'
        font-size 40 text 273,202 '{sub}'""")
