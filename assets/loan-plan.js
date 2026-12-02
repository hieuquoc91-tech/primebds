// Bảng tính vay ngân hàng dự kiến – Bcons Riverside
// Logic giống file Bcons_Riverside_Bang_Tinh_Vay.xlsx:
//  PA02: CĐT trả lãi thay 18 tháng đầu, ân hạn gốc đến tháng 36, sau đó gốc chia đều số tháng còn lại.
//  PA03: lãi cố định 6,9% 24 tháng, gốc chia đều cả kỳ vay ngay từ tháng 1.
//  Lãi tính trên dư nợ giảm dần: lãi tháng = dư nợ đầu kỳ × lãi năm / 12.
(function(){
  var box=document.getElementById('loan'); if(!box) return;
  var $=function(s){return box.querySelector(s);};
  var SUPPORT=18, GRACE=36, FIXM=24, FIXR=0.069;
  var state={pa:'pa2'},unlocked=false;
  var KEY='primebds_bcr_loan_unlock',FILE='assets/files/Bcons_Riverside_Bang_Tinh_Vay.xlsx';
  var fmt=function(n){return Math.round(n).toLocaleString('vi-VN');};
  var tr=function(n){return (n/1e6).toLocaleString('vi-VN',{maximumFractionDigits:1})+' tr';};
  var ty=function(n){if(n<1e9)return (n/1e6).toLocaleString('vi-VN',{maximumFractionDigits:1})+' tr';return (n/1e9).toLocaleString('vi-VN',{maximumFractionDigits:2})+' tỷ';};

  function schedule(loan,n,rate,pa){
    var rows=[],bal=loan;
    for(var m=1;m<=n;m++){
      var r,pr,it,sp=0,phase;
      if(pa==='pa2'){
        r=rate; pr=m<=GRACE?0:Math.min(bal,loan/(n-GRACE));
        if(m<=SUPPORT){sp=bal*r/12;it=0;phase=0;}else{it=bal*r/12;phase=m<=GRACE?1:2;}
      }else{
        r=m<=FIXM?FIXR:rate; pr=Math.min(bal,loan/n); it=bal*r/12; phase=m<=FIXM?0:2;
      }
      rows.push({m:m,open:bal,p:pr,i:it,s:sp,t:pr+it,ph:phase,r:r});
      bal-=pr;
    }
    return rows;
  }
  var sum=function(a,k){return a.reduce(function(s,x){return s+x[k];},0);};

  // ---- biểu đồ canvas ----
  var cv=$('#l-chart'),ctx=cv.getContext('2d'),rows=[],hover=-1;
  var COL=['#1f8fb8','#f0c977','#d4a24c'];
  function drawChart(){
    var dpr=Math.min(window.devicePixelRatio||1,2),W=cv.clientWidth,H=cv.clientHeight;
    if(cv.width!==Math.round(W*dpr)){cv.width=Math.round(W*dpr);cv.height=Math.round(H*dpr);}
    ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,W,H);
    if(!rows.length)return;
    var padL=44,padB=22,padT=12,cw=W-padL-8,ch=H-padB-padT;
    var max=Math.max.apply(null,rows.map(function(r){return Math.max(r.t,r.s);}))*1.12||1;
    ctx.font='500 10px "Be Vietnam Pro",sans-serif';ctx.fillStyle='rgba(255,255,255,.5)';ctx.textAlign='right';
    ctx.strokeStyle='rgba(255,255,255,.08)';
    for(var g=0;g<=3;g++){var v=max*g/3,y=padT+ch-ch*g/3;ctx.beginPath();ctx.moveTo(padL,y);ctx.lineTo(W-8,y);ctx.stroke();ctx.fillText(Math.round(v/1e6)+'tr',padL-6,y+3);}
    var bw=cw/rows.length;
    rows.forEach(function(r,k){
      var x=padL+k*bw;
      if(r.s>0){var hs=ch*r.s/max;ctx.fillStyle='rgba(31,143,184,'+(k===hover?.9:.45)+')';ctx.fillRect(x,padT+ch-hs,Math.max(bw-.3,.6),hs);}
      var h=ch*r.t/max;ctx.fillStyle=k===hover?'#fff':COL[r.ph];ctx.fillRect(x,padT+ch-h,Math.max(bw-.3,.6),h);
    });
    ctx.textAlign='center';ctx.fillStyle='rgba(255,255,255,.5)';
    var n=rows.length,step=n>180?60:n>96?24:12;
    for(var mm=step;mm<=n;mm+=step){if(padL+(mm-.5)*bw>W-26)break;ctx.fillText('Năm '+mm/12,padL+(mm-.5)*bw,H-6);}
    if(hover>=0){var r=rows[hover],x=padL+(hover+.5)*bw;
      var txt1='Tháng '+r.m+' · khách trả '+fmt(r.t)+' đ',txt2=r.s>0?'CĐT trả lãi thay: '+fmt(r.s)+' đ':'Gốc '+fmt(r.p)+' · Lãi '+fmt(r.i)+' ('+(r.r*100).toLocaleString('vi-VN')+'%)';
      ctx.font='600 11px "Be Vietnam Pro",sans-serif';var w=Math.max(ctx.measureText(txt1).width,ctx.measureText(txt2).width)+20;
      var bx=Math.min(Math.max(x-w/2,padL),W-w-4);
      ctx.fillStyle='rgba(255,255,255,.96)';ctx.beginPath();if(ctx.roundRect)ctx.roundRect(bx,padT,w,40,8);else ctx.rect(bx,padT,w,40);ctx.fill();
      ctx.fillStyle='#0b1f3a';ctx.textAlign='left';ctx.fillText(txt1,bx+10,padT+16);
      ctx.font='500 10.5px "Be Vietnam Pro",sans-serif';ctx.fillStyle='#5d6b82';ctx.fillText(txt2,bx+10,padT+31);}
  }
  function pick(e){var b=cv.getBoundingClientRect(),x=(e.touches?e.touches[0].clientX:e.clientX)-b.left-44,bw=(b.width-52)/rows.length;
    var k=Math.floor(x/bw);hover=(k>=0&&k<rows.length)?k:-1;drawChart();}
  cv.addEventListener('mousemove',pick);cv.addEventListener('touchstart',pick,{passive:true});cv.addEventListener('touchmove',pick,{passive:true});
  cv.addEventListener('mouseleave',function(){hover=-1;drawChart();});
  window.addEventListener('resize',drawChart);

  function upd(){
    var area=+$('#l-type').value,ppm=+$('#l-ppm').value,pct=+$('#l-pct').value,yrs=+$('#l-years').value,rate=+$('#l-rate').value/100;
    $('#lo-ppm').textContent=ppm.toLocaleString('vi-VN')+' tr/m²';$('#lo-pct').textContent=pct+'%';
    $('#lo-years').textContent=yrs+' năm';$('#lo-rate').textContent=(+$('#l-rate').value).toLocaleString('vi-VN')+'%/năm';
    var ua=unlocked?parseFloat(($('#l-area').value||'').replace(',','.')):0,
        um=unlocked?parseFloat(($('#l-amount').value||'').replace(',','.')):0;
    if(ua>0)area=ua;
    var price=area*ppm*1e6,loan=price*pct/100,n=yrs*12;
    if(um>0){loan=um*1e6;$('#lo-pct').textContent='Tự nhập · '+Math.round(loan/price*100)+'% giá căn';}
    $('#l-pct').disabled=um>0;
    rows=loan>0?schedule(loan,n,rate,state.pa):[];
    $('#lr-price').textContent=ty(price);$('#lr-own').textContent=ty(Math.max(price-loan,0));$('#lr-loan').textContent=ty(loan);
    var ph=$('#l-phases'),html='';
    if(!rows.length){html='<div class="ph"><b>Không vay</b><span>Thanh toán bằng vốn tự có.</span></div>';}
    else if(state.pa==='pa2'){
      html='<div class="ph p0"><small>Tháng 1 – '+SUPPORT+'</small><b>0 đ</b><span>CĐT trả lãi thay, khách chưa trả gốc</span></div>'+
           '<div class="ph p1"><small>Tháng '+(SUPPORT+1)+' – '+GRACE+'</small><b>'+tr(rows[SUPPORT].t)+'/tháng</b><span>Chỉ trả lãi (ân hạn gốc)</span></div>'+
           '<div class="ph p2"><small>Từ tháng '+(GRACE+1)+'</small><b>'+tr(rows[GRACE].t)+'/tháng</b><span>Gốc '+tr(rows[GRACE].p)+' + lãi, giảm dần mỗi tháng</span></div>';
    }else{
      html='<div class="ph p0"><small>Tháng 1 – '+FIXM+' · lãi 6,9%</small><b>'+tr(rows[0].t)+'/tháng</b><span>Giảm dần còn '+tr(rows[FIXM-1].t)+' ở tháng '+FIXM+'</span></div>'+
           '<div class="ph p2"><small>Từ tháng '+(FIXM+1)+' · thả nổi</small><b>'+tr(rows[FIXM].t)+'/tháng</b><span>Gốc '+tr(rows[0].p)+' + lãi, giảm dần mỗi tháng</span></div>';
    }
    ph.innerHTML=html;
    var tI=sum(rows,'i'),tS=sum(rows,'s');
    $('#lr-int').textContent=ty(tI);$('#lr-total').textContent=ty(loan+tI);
    var sup=$('#lr-sup-row');sup.style.display=tS>0?'':'none';$('#lr-sup').textContent=ty(tS);
    // bảng theo năm
    var tb='';for(var y=0;y*12<rows.length;y++){var s=rows.slice(y*12,y*12+12);
      tb+='<tr><td>'+(y+1)+'</td><td>'+fmt(sum(s,'p'))+'</td><td>'+fmt(sum(s,'i'))+'</td><td>'+(sum(s,'s')?fmt(sum(s,'s')):'–')+'</td><td><b>'+fmt(sum(s,'t'))+'</b></td><td>'+fmt(s[s.length-1].open-s[s.length-1].p)+'</td></tr>';}
    $('#l-table tbody').innerHTML=tb;
    hover=-1;drawChart();
  }
  box.querySelectorAll('[data-pa]').forEach(function(b){b.addEventListener('click',function(){
    state.pa=b.dataset.pa;box.querySelectorAll('[data-pa]').forEach(function(x){x.classList.toggle('active',x===b);});
    $('#l-legend').innerHTML=state.pa==='pa2'
      ?'<i style="background:#1f8fb8"></i>CĐT trả lãi thay <i style="background:#f0c977"></i>Khách trả lãi <i style="background:#d4a24c"></i>Gốc + lãi'
      :'<i style="background:#1f8fb8"></i>Lãi cố định 6,9% <i style="background:#d4a24c"></i>Lãi thả nổi';
    upd();});});
  box.querySelectorAll('input,select').forEach(function(i){i.addEventListener('input',upd);});

  // Gọi từ mục Mặt bằng: chọn đúng loại căn rồi cuộn xuống
  window.loanPick=function(area){var s=$('#l-type');for(var k=0;k<s.options.length;k++)if(+s.options[k].value===+area)s.selectedIndex=k;upd();};
  // Gợi ý trả góp ngắn trong từng tab mặt bằng
  document.querySelectorAll('.plan-loan[data-area]').forEach(function(el){
    var area=+el.dataset.area,price=area*48e6,loan=price*0.5,r=schedule(loan,300,0.125,'pa2');
    el.innerHTML='<div class="pl-h"><span>Vay 50% dự kiến · PA 02</span><b>'+ty(price)+'</b></div>'+
      '<div class="pl-steps"><div><small>Tháng 1–18</small><b>0 đ</b></div><div><small>Tháng 19–36</small><b>'+tr(r[18].t)+'</b></div><div><small>Từ tháng 37</small><b>'+tr(r[36].t)+'</b></div></div>'+
      '<a href="#tinh-vay" class="pl-go">Xem lịch trả nợ căn này →</a>';
    el.querySelector('.pl-go').addEventListener('click',function(){window.loanPick(area);});
  });
  // ---- Khóa: phải để lại họ tên + SĐT + loại căn mới nhập trực tiếp & tải Excel ----
  function unlock(area){
    unlocked=true;
    $('#l-area').disabled=false;$('#l-amount').disabled=false;
    $('#l-pro').classList.add('on');$('#l-lockbadge').textContent='✓ Đã mở khóa';
    $('#l-pro-hint').textContent='Để trống ô nào thì bảng tự lấy theo loại căn và tỷ lệ vay phía dưới.';
    if(area){$('#l-area').value=area;window.loanPick(area);}
    var g=document.getElementById('l-gate');if(g)g.hidden=true;
    var u=document.getElementById('l-unlocked');u.hidden=false;
    document.getElementById('l-dl').setAttribute('href',FILE);
    upd();
  }
  try{if(localStorage.getItem(KEY))unlock();}catch(_){}
  var gate=document.getElementById('l-gate');
  if(gate){
    var err=document.getElementById('l-err');
    gate.addEventListener('submit',function(e){
      e.preventDefault();
      if(gate.website.value)return;                                   // ô chống spam
      var name=gate.elements['name'].value.trim(),phone=gate.phone.value.replace(/[\s.\-]/g,''),sel=gate.unit;
      [gate.elements['name'],gate.phone,sel].forEach(function(x){x.classList.remove('bad');});
      var bad=[];
      if(name.length<2){bad.push('họ tên');gate.elements['name'].classList.add('bad');}
      if(!/^(0|\+?84)\d{9}$/.test(phone)){bad.push('số điện thoại (10 số)');gate.phone.classList.add('bad');}
      if(!sel.value){bad.push('loại căn quan tâm');sel.classList.add('bad');}
      if(bad.length){err.textContent='Anh/chị vui lòng nhập '+bad.join(', ')+'.';return;}
      err.textContent='';
      var btn=gate.querySelector('button'),lbl=btn.textContent;btn.disabled=true;btn.textContent='Đang mở khóa...';
      var A=window.AGENT||{},area=sel.options[sel.selectedIndex].dataset.area||'';
      var d={time:new Date().toLocaleString('vi-VN'),name:name,phone:phone,project:'Bcons Riverside (Q.8)',unit:sel.value,
             need:'Mở khóa bảng tính vay ngân hàng · '+(state.pa==='pa2'?'PA 02':'PA 03'),page:document.title+' · Bảng tính vay'};
      var done=function(){btn.disabled=false;btn.textContent=lbl;try{localStorage.setItem(KEY,'1');}catch(_){}unlock(area);};
      if(A.leadEndpoint){fetch(A.leadEndpoint,{method:'POST',mode:'no-cors',body:new URLSearchParams(d)}).then(done,done);}else done();
    });
  }
  upd();
  if(document.fonts&&document.fonts.ready)document.fonts.ready.then(drawChart);
})();
