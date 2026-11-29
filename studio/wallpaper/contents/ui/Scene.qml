import QtQuick

Item {
    id: scene
    property string mode: "aurora"
    property real speed: 1
    property bool paused: false
    property real elapsed: 0
    readonly property real canvasScale: Math.max(width/960, height/540)
    clip: true

    Rectangle { anchors.fill: parent; color: "#080e23" }
    Canvas {
        id: canvas
        width: 960; height: 540
        x: (scene.width-width*scene.canvasScale)/2
        y: (scene.height-height*scene.canvasScale)/2
        transform: Scale { xScale: scene.canvasScale; yScale: scene.canvasScale }
        renderStrategy: Canvas.Threaded
        onPaint: {
            const ctx = getContext("2d");
            const w = 960, h = 540, t = scene.elapsed;
            ctx.clearRect(0, 0, w, h);
            const bg = ctx.createLinearGradient(0, 0, w, h);
            const warm = scene.mode === "sunset" || scene.mode === "sakura";
            bg.addColorStop(0, warm ? (scene.mode === "sakura" ? "#49335e" : "#292448") : "#070d24");
            bg.addColorStop(.6, warm ? (scene.mode === "sakura" ? "#cd8aa7" : "#cc756f") : "#12223d");
            bg.addColorStop(1, warm ? "#f5c09a" : (scene.mode === "rain" ? "#241134" : "#102e41"));
            ctx.fillStyle = bg; ctx.fillRect(0, 0, w, h);
            if (scene.mode === "ocean") {
                const sea = ctx.createLinearGradient(0, 0, 0, h);
                sea.addColorStop(0,"#071b36"); sea.addColorStop(.55,"#126c85"); sea.addColorStop(1,"#1dada6");
                ctx.fillStyle=sea; ctx.fillRect(0,0,w,h);
                for(let layer=0;layer<9;++layer) {
                    ctx.beginPath();
                    for(let x=0;x<=w;x+=8) {
                        const y=170+layer*43+Math.sin(x/(90+layer*12)+t*(.25+layer*.02)+layer)*19;
                        if(x===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);
                    }
                    ctx.lineTo(w,h);ctx.lineTo(0,h);ctx.closePath();
                    ctx.fillStyle="rgba(74,220,207,"+(.025+layer*.008)+")";ctx.fill();
                    ctx.strokeStyle="rgba(167,246,242,"+(.05+layer*.01)+")";ctx.lineWidth=1;ctx.stroke();
                }
            } else if (scene.mode === "matrix") {
                ctx.fillStyle="#06120f";ctx.fillRect(0,0,w,h);
                ctx.font="13px monospace";
                for(let i=0;i<60;++i) {
                    const x=i*17, y=(t*(24+i%6*7)+i*79)%(h+170)-100;
                    for(let j=0;j<9;++j) {
                        ctx.globalAlpha=(1-j/10)*.65;
                        ctx.fillStyle=j===0?"#cbffe5":"#45c58a";
                        ctx.fillText((i+j+Math.floor(t))%3===0?"1":"0",x,y-j*16);
                    }
                }
            } else if (warm) {
                const sunX = w*.68 + Math.sin(t*.025)*12, sunY = h*.48;
                const glow = ctx.createRadialGradient(sunX, sunY, 15, sunX, sunY, 180);
                glow.addColorStop(0, "rgba(255,229,185,0.55)");
                glow.addColorStop(1, "rgba(255,202,172,0)");
                ctx.fillStyle = glow; ctx.fillRect(0,0,w,h);
                ctx.fillStyle = "#ffe0b6";
                ctx.beginPath(); ctx.arc(sunX, sunY, 50, 0, Math.PI*2); ctx.fill();
                for (let layer=0; layer<4; ++layer) {
                    ctx.fillStyle = ["#98758c", "#795c7f", "#584466", "#342c48"][layer];
                    ctx.beginPath(); ctx.moveTo(0,h);
                    for (let x=0; x<=w; x+=12) {
                        const y = 340+layer*44 + Math.sin(x/(130+layer*30)+layer+t*.015)*30;
                        ctx.lineTo(x,y);
                    }
                    ctx.lineTo(w,h); ctx.closePath(); ctx.fill();
                }
                for (let i=0; i<18; ++i) {
                    const x = (i*137 + t*(4+i%3))%w;
                    const y = 90+(i*73)%260 + Math.sin(t*.3+i)*12;
                    ctx.fillStyle = scene.mode === "sakura" ? "#ffdaeb" : "#ffe3b1";
                    ctx.globalAlpha = .22 + .18*Math.sin(t*.4+i);
                    ctx.beginPath(); ctx.arc(x,y,1.5+i%2,0,Math.PI*2); ctx.fill();
                }
            } else if (scene.mode === "rain") {
                for (let i = 0; i < 110; ++i) {
                    const x = (i * 137.31) % w;
                    const y = (i * 61.71 + t * (60 + i % 80)) % (h+80) - 40;
                    ctx.strokeStyle = i % 3 ? "#647ccb" : "#e589dd";
                    ctx.globalAlpha = 0.25 + (i%5)*0.1;
                    ctx.lineWidth = 1 + i % 2;
                    ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x-8, y+28); ctx.stroke();
                }
            } else {
                for (let i = 0; i < 140; ++i) {
                    const x = (i * 137.31) % w, y = (i * 79.73) % h;
                    ctx.globalAlpha = 0.2 + 0.6 * (1+Math.sin(t*(0.4+i%3*.2)+i))/2;
                    ctx.fillStyle = i%7 ? "#d9ecff" : "#ffd3ac";
                    ctx.beginPath(); ctx.arc(x, y, i%6 === 0 ? 1.5 : .7, 0, Math.PI*2); ctx.fill();
                }
                if (scene.mode === "aurora") {
                    for (let ribbon = 0; ribbon < 4; ++ribbon) {
                        const gradient = ctx.createLinearGradient(0, 75, 0, 460);
                        const colors = ["82,244,182", "87,180,244", "162,115,242", "74,220,210"];
                        gradient.addColorStop(0, "rgba("+colors[ribbon]+",0)");
                        gradient.addColorStop(.45, "rgba("+colors[ribbon]+",0.15)");
                        gradient.addColorStop(1, "rgba("+colors[ribbon]+",0)");
                        ctx.fillStyle = gradient; ctx.globalAlpha = 1;
                        ctx.beginPath();
                        for (let x = 0; x <= w; x += 12) {
                            const y = 140+ribbon*32+Math.sin(x/160+t*.27+ribbon)*65+Math.sin(x/80-t*.18)*24;
                            if (x === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
                        }
                        for (let x = w; x >= 0; x -= 12) {
                            const y = 330+ribbon*28+Math.sin(x/160+t*.27+ribbon)*65;
                            ctx.lineTo(x, y);
                        }
                        ctx.closePath(); ctx.fill();
                    }
                } else {
                    // Slow shooting stars, staggered across the sky.
                    for (let j=0; j<3; ++j) {
                        const phase = (t+j*4.7)%14;
                        if (phase < 1.8) {
                            const x = 70+j*270+phase*175, y = 30+j*45+phase*95;
                            const trail = ctx.createLinearGradient(x-90,y-48,x,y);
                            trail.addColorStop(0,"transparent"); trail.addColorStop(1,"#e6f5ff");
                            ctx.globalAlpha = Math.sin(phase/1.8*Math.PI);
                            ctx.strokeStyle=trail; ctx.lineWidth=2;
                            ctx.beginPath(); ctx.moveTo(x-90,y-48); ctx.lineTo(x,y); ctx.stroke();
                        }
                    }
                }
            }
            ctx.globalAlpha = 1;
            // Quiet silhouetted hills anchor the scene.
            ctx.fillStyle = scene.mode === "ocean" ? "#083c49" : "#070d1b";
            ctx.beginPath(); ctx.moveTo(0,h);
            for (let x=0; x<=w; x+=12) ctx.lineTo(x, h-35-Math.sin(x/190)*22-Math.cos(x/79)*12);
            ctx.lineTo(w,h); ctx.closePath(); ctx.fill();
        }
    }
    Timer {
        interval: 42; repeat: true; running: scene.visible && !scene.paused
        onTriggered: { scene.elapsed += .042 * scene.speed; canvas.requestPaint(); }
    }
    onModeChanged: canvas.requestPaint()
    Component.onCompleted: canvas.requestPaint()
}
