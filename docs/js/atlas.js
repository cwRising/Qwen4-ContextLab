// Project an indexed stack of translucent research pages onto the hero canvas.
(() => {
 const g=document.querySelector('#atlas').getContext('2d');
 g.scale(2,2);
 function line(x,y,u,v,color,w=1) {
   g.beginPath(); g.moveTo(x,y);g.lineTo(u,v);
   g.strokeStyle=color;g.lineWidth=w;g.stroke();
 }
 function dot(x,y,r,color){
   g.fillStyle=color;g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.fill();
 }
 for(let x=24;x<650;x+=19) for(let y=28;y<485;y+=19)
    dot(x,y,.95,'rgba(36,91,181,'+(.27*Math.sin(x/650*Math.PI)*Math.sin(y/490*Math.PI))+')');
 g.save();
 g.translate(340,380);g.scale(1,.32);
 const shadow=g.createRadialGradient(0,0,10,0,0,275);
 shadow.addColorStop(0,'#203fa491'); shadow.addColorStop(1,'#345ae800');
 dot(0,0,280,shadow);g.restore();
 // Each offset advances the stack along the depth axis.
 function page(i){
   const selected=i===10, front=i===0;
   const x=60+i*17,y=257-i*8.9-(selected?48:0);
   g.save();g.transform(1,.51,0,1,x,y);
   const glass=g.createLinearGradient(0,0,163,130);
   glass.addColorStop(0,selected?'#74ffe6':front?'#ffffffec':'#c0dfff9a');
   glass.addColorStop(.46,selected?'#00cbbf':front?'#b9dbffdb':'#619dff62');
   glass.addColorStop(1,selected?'#0082cd':front?'#7084f9e6':'#3a38d999');
   g.fillStyle=glass;
   g.beginPath();g.roundRect(0,0,169,154,9);
   g.shadowBlur=selected?36:11;g.shadowColor=selected?'#00e2d6':'#1e43b15c';g.fill();
   g.shadowBlur=0;g.strokeStyle=selected?'#0085a3':'#3655cece';g.lineWidth=selected?2:1.15;g.stroke();
   g.beginPath();g.roundRect(2,2,165,150,7);
   g.strokeStyle=selected?'#feffff':'#ffffffb8';g.stroke();
   const ink=selected?'#005474':front?'#263cb1':'#244fdcb0';
   for(let k=0;k<3;k++)dot(16+9*k,14,2,ink);
   line(12,25,157,25,ink,.6);
   for(let k=0;k<9;k++){
      let z=16;
      for(let t=0;t<3;t++){
        const end=z+10+((i*13+k*8+t*11)%34);
        line(z,40+k*11,Math.min(151,end),40+k*11,ink,k===0?4:2);
        z=end+9;
      }
   }
   if(front){
      g.fillStyle='#eefaff';g.fillRect(12,79,145,11);
      line(16,84,45,84,'#00afa7',5);line(49,84,123,84,'#00afa7',5);
   }
   g.restore();
 }
 for(let i=23;i>=0;i--)page(i);
 g.setLineDash([4,5]);line(185,405,582,196,'#7291cb');g.setLineDash([]);
 const sx=306,sy=200;
 for(let i=3;i>0;i--)dot(sx,sy,i*12,'#c8fff840');
 dot(sx,sy,9,'#fff');dot(sx,sy,5,'#00a9a1');
 line(sx,sy-10,sx,64,'#057082',1.25);line(sx,64,270,64,'#057082',1.25);
 g.fillStyle='#0b2845';g.beginPath();g.roundRect(103,45,168,38,8);g.fill();
 g.font='bold 13px monospace';g.fillStyle='#72ffdf';g.fillText('✓',118,69);
 g.fillStyle='#fff';g.fillText('SOURCE S000011',139,69);
 g.font='12px monospace';g.fillStyle='#354c87';
 g.fillText('01',45,432);g.fillText('N',612,258);
})();
