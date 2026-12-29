const views = ["dashboard","chat","quiz","summarize","search","notes"];
const titles = {dashboard:"Dashboard",chat:"AI Chat",quiz:"Quiz Generator",summarize:"Summarize",search:"Search",notes:"My Notes"};
function showView(name){
  document.querySelectorAll(".view").forEach(v=>v.classList.toggle("active",v.id===`${name}-view`));
  document.querySelectorAll(".nav-link").forEach(b=>b.classList.toggle("active",b.dataset.view===name));
  document.getElementById("page-title").textContent=titles[name]||"Dashboard";
  if(name==="notes") loadNotes();
}
document.querySelectorAll("[data-view]").forEach(b=>b.addEventListener("click",()=>showView(b.dataset.view)));
document.querySelectorAll("[data-open]").forEach(b=>b.addEventListener("click",()=>showView(b.dataset.open)));
function toast(message){const t=document.getElementById("toast");t.textContent=message;t.classList.add("show");setTimeout(()=>t.classList.remove("show"),2600)}
function addChat(role,text){
  const box=document.getElementById("chat-box"), div=document.createElement("div");
  div.className=`chat-message ${role}`;
  const name=document.createElement("b");name.textContent=role==="bot"?"Study Buddy AI":"You";
  const p=document.createElement("p");p.textContent=text;
  div.append(name,p);box.append(div);box.scrollTop=box.scrollHeight;
}
async function postJSON(url,data){
  const r=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
  const j=await r.json();if(!r.ok)throw new Error(j.error||"Something went wrong");return j;
}
document.getElementById("chat-form").addEventListener("submit",async e=>{
  e.preventDefault();const input=document.getElementById("chat-input"),message=input.value.trim();if(!message)return;
  addChat("user",message);input.value="";
  const btn=e.target.querySelector("button");btn.disabled=true;btn.textContent="Thinking...";
  try{
    const data=await postJSON("/api/chat",{message,subject:document.getElementById("subject").value,level:document.getElementById("level").value,language:document.getElementById("language").value});
    addChat("bot",data.answer);
  }catch(err){addChat("bot",`Error: ${err.message}`)}
  finally{btn.disabled=false;btn.textContent="Send ↑"}
});
let currentQuiz=null;
document.getElementById("make-quiz").addEventListener("click",async()=>{
  const topic=document.getElementById("quiz-topic").value.trim(),area=document.getElementById("quiz-area"),btn=document.getElementById("make-quiz");
  if(!topic)return toast("Enter a topic first.");btn.disabled=true;btn.textContent="Generating...";
  try{
    currentQuiz=await postJSON("/api/quiz",{topic});area.innerHTML="";
    currentQuiz.questions.forEach((q,i)=>{
      const card=document.createElement("div");card.className="quiz-question";
      const h=document.createElement("h4");h.textContent=`${i+1}. ${q.question}`;card.append(h);
      q.options.forEach((opt,k)=>{
        const label=document.createElement("label");label.className="option";
        const radio=document.createElement("input");radio.type="radio";radio.name=`q${i}`;radio.value=k;
        label.append(radio,document.createTextNode(opt));card.append(label);
      });area.append(card);
    });
    const submit=document.createElement("button");submit.className="primary-btn";submit.textContent="Submit answers";submit.onclick=submitQuiz;area.append(submit);
  }catch(err){area.textContent=err.message}
  finally{btn.disabled=false;btn.textContent="Generate quiz"}
});
async function submitQuiz(){
  if(!currentQuiz)return;let score=0;
  currentQuiz.questions.forEach((q,i)=>{const selected=document.querySelector(`input[name="q${i}"]:checked`);if(selected&&Number(selected.value)===Number(q.answer))score++});
  const topic=document.getElementById("quiz-topic").value.trim();
  try{await postJSON("/api/quiz-result",{topic,score,total:currentQuiz.questions.length})}catch(e){}
  const area=document.getElementById("quiz-area");
  const result=document.createElement("div");result.className="result-panel";result.textContent=`Your score: ${score}/${currentQuiz.questions.length}\n\n`+currentQuiz.questions.map((q,i)=>`${i+1}. Correct answer: ${q.options[q.answer]}\n${q.explanation||""}`).join("\n\n");area.append(result);toast("Quiz submitted!");
}
document.getElementById("make-summary").addEventListener("click",async()=>{
  const text=document.getElementById("summary-input").value.trim(),out=document.getElementById("summary-result"),btn=document.getElementById("make-summary");
  if(!text)return toast("Paste your lesson content first.");btn.disabled=true;btn.textContent="Summarizing...";
  try{const data=await postJSON("/api/summarize",{text});out.textContent=data.summary;out.classList.remove("hidden")}
  catch(err){out.textContent=err.message;out.classList.remove("hidden")}
  finally{btn.disabled=false;btn.textContent="Create summary"}
});
document.getElementById("search-button").addEventListener("click",async()=>{
  const q=document.getElementById("search-input").value.trim(),area=document.getElementById("search-results");area.innerHTML="";
  if(!q)return toast("Type something to search.");
  try{const r=await fetch(`/api/search?q=${encodeURIComponent(q)}`),data=await r.json();
    if(!data.results.length){area.textContent="No matching study history found.";return}
    data.results.forEach(item=>{const d=document.createElement("div");d.className="recent-item";const b=document.createElement("b");b.textContent=item.role==="user"?"Your question":"AI answer";const p=document.createElement("p");p.textContent=item.content;d.append(b,p);area.append(d)});
  }catch(e){area.textContent=e.message}
});
document.getElementById("save-note").addEventListener("click",async()=>{
  const title=document.getElementById("note-title").value.trim(),content=document.getElementById("note-content").value.trim();
  try{await postJSON("/api/notes",{title,content});document.getElementById("note-title").value="";document.getElementById("note-content").value="";toast("Note saved!");loadNotes()}
  catch(e){toast(e.message)}
});
async function loadNotes(){
  const area=document.getElementById("notes-list");area.innerHTML="";
  try{const r=await fetch("/api/notes"),data=await r.json();data.notes.forEach(n=>{const card=document.createElement("div");card.className="note-card";const h=document.createElement("h4");h.textContent=n.title;const p=document.createElement("p");p.textContent=n.content;card.append(h,p);area.append(card)})}
  catch(e){area.textContent=e.message}
}
