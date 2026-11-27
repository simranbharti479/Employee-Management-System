(() => {
 const canvas=document.getElementById("snakeCanvas");
 if(!canvas)return;
 const ctx=canvas.getContext("2d"), size=20, cols=24, rows=18;
 let snake, food, dx, dy, score, timer=null, running=false, ended=false;
 let best=Number(document.getElementById("best").textContent)||0;
 const scoreEl=document.getElementById("score"), overlay=document.getElementById("overlay");
 const startBtn=document.getElementById("startBtn"), restartBtn=document.getElementById("restartBtn");
 function reset(){
  snake=[{x:7,y:9},{x:6,y:9},{x:5,y:9}];dx=1;dy=0;score=0;ended=false;
  scoreEl.textContent="000";placeFood();draw();
 }
 function placeFood(){
  do{food={x:Math.floor(Math.random()*cols),y:Math.floor(Math.random()*rows)}}
  while(snake.some(p=>p.x===food.x&&p.y===food.y));
 }
 function draw(){
  ctx.fillStyle="#0b1020";ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.strokeStyle="rgba(135,150,210,.07)";ctx.lineWidth=1;
  for(let x=0;x<=canvas.width;x+=size){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,canvas.height);ctx.stroke()}
  for(let y=0;y<=canvas.height;y+=size){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(canvas.width,y);ctx.stroke()}
  ctx.shadowBlur=18;ctx.shadowColor="#ff6b9e";ctx.fillStyle="#ff6b9e";
  ctx.beginPath();ctx.arc(food.x*size+10,food.y*size+10,7,0,Math.PI*2);ctx.fill();
  snake.forEach((p,i)=>{ctx.shadowColor="#5cf2c2";ctx.shadowBlur= i===0?16:7;ctx.fillStyle=i===0?"#b7ffe9":"#42d6ad";roundRect(p.x*size+2,p.y*size+2,16,16,5)});
  ctx.shadowBlur=0;
 }
 function roundRect(x,y,w,h,r){ctx.beginPath();ctx.roundRect(x,y,w,h,r);ctx.fill()}
 function tick(){
  const head={x:snake[0].x+dx,y:snake[0].y+dy};
  if(head.x<0||head.y<0||head.x>=cols||head.y>=rows||snake.some((p,i)=>i>0&&p.x===head.x&&p.y===head.y)){gameOver();return}
  snake.unshift(head);
  if(head.x===food.x&&head.y===food.y){score+=10;scoreEl.textContent=String(score).padStart(3,"0");placeFood()}
  else snake.pop();
  draw();
 }
 function start(){
  if(running)return;
  if(ended)reset();
  overlay.classList.add("hidden");running=true;
  timer=setInterval(tick,115);
 }
 function gameOver(){
  clearInterval(timer);timer=null;running=false;ended=true;
  overlay.classList.remove("hidden");
  overlay.querySelector(".overlay-icon").textContent="🏁";
  overlay.querySelector("h2").textContent="Game over!";
  overlay.querySelector("p").textContent="You scored "+score+" points. Ready for another round?";
  startBtn.textContent="Play again →";
  if(score>best){best=score;document.getElementById("best").textContent=best;saveScore(score)}
 }
 async function saveScore(value){
  try{
   await fetch("/api/game-score",{method:"POST",headers:{"Content-Type":"application/json","X-CSRF-Token":window.CSRF_TOKEN},body:JSON.stringify({score:value})});
  }catch(e){console.log("Could not save score",e)}
 }
 function change(dir){
  if(dir==="up"&&dy!==1){dx=0;dy=-1}
  if(dir==="down"&&dy!==-1){dx=0;dy=1}
  if(dir==="left"&&dx!==1){dx=-1;dy=0}
  if(dir==="right"&&dx!==-1){dx=1;dy=0}
 }
 document.addEventListener("keydown",e=>{
  const key=e.key.toLowerCase(), map={arrowup:"up",w:"up",arrowdown:"down",s:"down",arrowleft:"left",a:"left",arrowright:"right",d:"right"};
  if(map[key]){e.preventDefault();change(map[key])}
  if(key===" "&&!running){e.preventDefault();start()}
 });
 document.querySelectorAll("[data-dir]").forEach(b=>b.addEventListener("click",()=>change(b.dataset.dir)));
 startBtn.addEventListener("click",start);
 restartBtn.addEventListener("click",()=>{clearInterval(timer);timer=null;running=false;reset();overlay.classList.remove("hidden");overlay.querySelector(".overlay-icon").textContent="🐍";overlay.querySelector("h2").textContent="Ready, player one?";overlay.querySelector("p").textContent="Collect the glowing orbs. Don't hit the walls or yourself!";startBtn.textContent="Start game →"});
 reset();
})();
