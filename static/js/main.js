
document.addEventListener("DOMContentLoaded", function () {

    document.querySelectorAll(".local-datetime")
        .forEach(function (element) {

            const date = new Date(element.dataset.utc);

            if (!Number.isNaN(date.getTime())) {

                element.textContent =
                    new Intl.DateTimeFormat("en-IN", {
                        dateStyle: "medium",
                        timeStyle: "short",
                        timeZone: "Asia/Kolkata"
                    }).format(date) + " IST";
            }
        });

});

// Show and hide password

document.addEventListener("DOMContentLoaded", function () {

    const toggle = document.getElementById("togglePassword");
    const password = document.getElementById("password");

    if (toggle && password) {

        toggle.addEventListener("click", function () {

            const hidden = password.type === "password";

            password.type = hidden ? "text" : "password";

            toggle.innerHTML = hidden
                ? '<i class="bi bi-eye-slash"></i>'
                : '<i class="bi bi-eye"></i>';

            toggle.setAttribute(
                "aria-label",
                hidden ? "Hide password" : "Show password"
            );

            toggle.setAttribute(
                "aria-pressed",
                String(hidden)
            );

        });

    }

});

document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("form[data-confirm]").forEach(form => form.addEventListener("submit", e => { if (!window.confirm(form.dataset.confirm)) e.preventDefault(); }));
    document.querySelectorAll(".availability-checkbox").forEach(box => {
        const row=box.closest(".availability-row");
        if (!row) return;
        const update=()=>row.querySelectorAll(".availability-time").forEach(el=>{el.disabled=!box.checked;el.required=box.checked;});
        box.addEventListener("change",update);update();
    });
    const photo=document.getElementById("profile_photo"),preview=document.getElementById("photoPreview"),placeholder=document.getElementById("photoPlaceholder");
    if(photo && preview && placeholder) {
        let objectUrl;
        photo.addEventListener("change",()=>{
            if(objectUrl) URL.revokeObjectURL(objectUrl);
            const file=photo.files[0];
            if(file && file.size<=2*1024*1024 && ["image/png","image/jpeg"].includes(file.type)){
                objectUrl=URL.createObjectURL(file);preview.src=objectUrl;preview.classList.remove("d-none");placeholder.classList.add("d-none");
            }else{preview.removeAttribute("src");preview.classList.add("d-none");placeholder.classList.remove("d-none");}
        });
    }
    const dob=document.getElementById("date_of_birth");if(dob){const d=new Date();d.setDate(d.getDate()-1);dob.max=d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");}
    const pass=document.querySelector(".registration-card #password");
    if(pass){const items=document.querySelectorAll(".password-requirements li");const update=()=>[pass.value.length>=8,/[A-Z]/.test(pass.value),/[a-z]/.test(pass.value),/[0-9]/.test(pass.value),/[^A-Za-z0-9\s]/.test(pass.value)].forEach((ok,i)=>{items[i]?.classList.toggle("text-success",ok)});pass.addEventListener("input",update);}
    document.querySelectorAll(".attendance-form").forEach(form=>{const select=form.querySelector(".attendance-status");const update=()=>{form.querySelectorAll('input[type="datetime-local"]').forEach(el=>el.disabled=select.value!=="present");};select.addEventListener("change",update);update();});
    const grid=document.getElementById("calendarGrid"),toggle=document.getElementById("calendarToggle");
    if(grid && toggle){
        let month=new Date();month.setDate(1);
        const data=[...document.querySelectorAll("[data-event-date]")].map(el=>el.dataset);
        function render(){grid.replaceChildren();document.getElementById("calMonth").textContent=month.toLocaleDateString("en-IN",{month:"long",year:"numeric"});for(const day of ["Sun","Mon","Tue","Wed","Thu","Fri","Sat"]){let el=document.createElement("div");el.className="weekday";el.textContent=day;grid.append(el);}for(let i=0;i<month.getDay();i++)grid.append(document.createElement("div"));let count=new Date(month.getFullYear(),month.getMonth()+1,0).getDate();for(let day=1;day<=count;day++){let el=document.createElement("div");el.textContent=String(day);let key=month.getFullYear()+"-"+String(month.getMonth()+1).padStart(2,"0")+"-"+String(day).padStart(2,"0");for(const e of data.filter(x=>x.eventDate===key)){let a=document.createElement("a");a.href=e.eventUrl;a.textContent=e.eventName;el.append(a);}grid.append(el);}}
        toggle.addEventListener("click",()=>{document.getElementById("calendarView").classList.toggle("d-none");render();});
        document.getElementById("calPrev").addEventListener("click",()=>{month.setMonth(month.getMonth()-1);render();});
        document.getElementById("calNext").addEventListener("click",()=>{month.setMonth(month.getMonth()+1);render();});
    }
});
document.addEventListener("DOMContentLoaded",()=>{
    if(document.getElementById("eventList") || document.querySelector(".hero-section")){
        window.setInterval(()=>{if(document.visibilityState==="visible"&&!document.querySelector("#calendarView:not(.d-none)")) window.location.reload();},60000);
    }
});
