#!/usr/bin/env bash
# Подготовка звуков FFmpeg (воспроизводимо, без загрузки из сети) → public/sfx/*.wav
# Использование: scripts/sfx.sh
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p public/sfx

# Запись настоящего бронзового колокольчика; используется только в SubscribePush.
# Fenodyrie, Bell ringing once.wav, CC0 1.0 (источник: https://freesound.org/s/583949/).
ffmpeg -v error -y -i assets/sfx/subscribe-bell.ogg -ar 48000 -ac 2 public/sfx/subscribe-bell.wav
F="ffmpeg -v error -y"
O="-ar 48000 -ac 2"

# Щелчок кашалота: очень короткий широкополосный импульс + низкий «тук» корпуса + подводное эхо.
$F -f lavfi -i "anoisesrc=c=white:a=1:d=0.6:seed=21" -f lavfi -i "sine=f=95:d=0.6" -filter_complex \
 "[0]highpass=f=900,lowpass=f=9000,afade=t=in:d=0.0008,afade=t=out:st=0.002:d=0.012:curve=exp,volume=1.6[n];\
  [1]afade=t=in:d=0.001,afade=t=out:st=0.004:d=0.05:curve=exp,volume=0.9[b];\
  [n][b]amix=inputs=2:normalize=0,aecho=0.8:0.5:60|140:0.35|0.2,lowpass=f=7000,loudnorm=I=-16:TP=-2" $O public/sfx/click.wav

# Серия щелчков кашалота (эхолокация, ~1 щелчок в 0.7 с, слегка неровно), 6 с.
$F -i public/sfx/click.wav -filter_complex \
 "[0]asplit=6[a][b][c][d][e][f];[b]adelay=700|700,volume=0.9[b2];[c]adelay=1350|1350,volume=0.85[c2];\
  [d]adelay=2100|2100,volume=0.9[d2];[e]adelay=2780|2780,volume=0.8[e2];[f]adelay=3500|3500,volume=0.75[f2];\
  [a][b2][c2][d2][e2][f2]amix=inputs=6:normalize=0,apad=pad_dur=1.5,aecho=0.7:0.4:400:0.25" $O public/sfx/clicks.wav

# Выдох кашалота: мощный шипящий поток воздуха с водяной пылью, 2.4 с.
$F -f lavfi -i "anoisesrc=c=pink:a=0.9:d=2.4:seed=5" -f lavfi -i "anoisesrc=c=brown:a=0.9:d=2.4:seed=6" -filter_complex \
 "[0]highpass=f=500,lowpass=f=6000,afade=t=in:d=0.06,afade=t=out:st=0.5:d=1.9:curve=exp[h];\
  [1]lowpass=f=260,afade=t=in:d=0.03,afade=t=out:st=0.25:d=1.2:curve=exp,volume=1.4[l];\
  [h][l]amix=inputs=2:normalize=0,loudnorm=I=-16:TP=-2" $O public/sfx/blow.wav

# Низкий гул глубины (подложка под тьму), 12 с, плавные края — зацикливается.
$F -f lavfi -i "sine=f=41:d=12" -f lavfi -i "sine=f=61.5:d=12" -f lavfi -i "anoisesrc=c=brown:a=0.5:d=12:seed=9" -filter_complex \
 "[0]volume=0.6,tremolo=f=0.15:d=0.5[a];[1]volume=0.25,tremolo=f=0.11:d=0.7[b];[2]lowpass=f=180,volume=0.8[c];\
  [a][b][c]amix=inputs=3:normalize=0,afade=t=in:d=2,afade=t=out:st=9.5:d=2.5,loudnorm=I=-24:TP=-6" $O public/sfx/drone.wav

# «Вжух» (быстрое движение объекта), 0.9 с.
$F -f lavfi -i "anoisesrc=c=pink:a=0.7:d=0.9:seed=11" -af \
 "highpass=f=400,lowpass=f=4000,afade=t=in:d=0.55:curve=exp,afade=t=out:st=0.55:d=0.35,loudnorm=I=-22:TP=-4" $O public/sfx/whoosh.wav

# Влажный шлепок (щупальца), 0.5 с.
$F -f lavfi -i "anoisesrc=c=pink:a=0.9:d=0.5:seed=14" -f lavfi -i "sine=f=120:d=0.5" -filter_complex \
 "[0]bandpass=f=900:w=1200,afade=t=in:d=0.004,afade=t=out:st=0.02:d=0.3:curve=exp[n];[1]afade=t=out:st=0.0:d=0.12:curve=exp,volume=0.6[s];\
  [n][s]amix=inputs=2:normalize=0,loudnorm=I=-20:TP=-3" $O public/sfx/slap.wav

# Металлический скрежет и хлопок сминаемого корпуса, 1.6 с.
$F -f lavfi -i "sine=f=170:d=1.6" -f lavfi -i "sine=f=243:d=1.6" -f lavfi -i "anoisesrc=c=brown:a=1:d=1.6:seed=3" -filter_complex \
 "[0]vibrato=f=7:d=0.6,volume=0.5[a];[1]vibrato=f=5:d=0.8,volume=0.35[b];[2]lowpass=f=400,afade=t=out:st=0.05:d=0.7:curve=exp,volume=1.5[c];\
  [a][b]amix=inputs=2:normalize=0,afade=t=in:d=0.3,afade=t=out:st=0.6:d=1:curve=exp,aecho=0.8:0.6:90|170:0.4|0.25[m];\
  [m][c]amix=inputs=2:normalize=0,loudnorm=I=-18:TP=-2" $O public/sfx/crunch.wav

# «Бип» сонара (появление узла на схеме), 0.8 с.
$F -f lavfi -i "sine=f=1320:d=0.8" -af \
 "afade=t=in:d=0.005,afade=t=out:st=0.03:d=0.5:curve=exp,aecho=0.6:0.5:180:0.3,volume=0.6,loudnorm=I=-24:TP=-6" $O public/sfx/beep.wav

# Мягкий низкий удар (акцент, титр), 2.5 с.
$F -f lavfi -i "sine=f=48:d=2.5" -f lavfi -i "anoisesrc=c=pink:a=0.4:d=2.5:seed=3" -filter_complex \
 "[0]volume=1.2[a];[1]lowpass=f=600,volume=0.5[b];[a][b]amix=inputs=2:normalize=0,afade=t=in:d=0.008,afade=t=out:st=0.03:d=2.4:curve=exp,loudnorm=I=-18:TP=-2" $O public/sfx/hit.wav

# ── Звуки главы 2 ──
# Песня кита: низкие плавные глиссандо с подводной реверберацией, 7 с.
$F -f lavfi -i "aevalsrc='0.5*sin(2*PI*(180*t+40*sin(2*PI*0.18*t)))*(0.5-0.5*cos(2*PI*t/7))':d=7:s=48000" -af \
 "lowpass=f=900,aecho=0.8:0.7:420|900:0.4|0.3,afade=t=in:d=1,afade=t=out:st=5:d=2,loudnorm=I=-26:TP=-6" $O public/sfx/whalesong.wav
# «Бульк» — всасывание воды, 1 с.
$F -f lavfi -i "aevalsrc='0.8*sin(2*PI*(90+260*t)*t)*exp(-3*t)':d=1:s=48000" -f lavfi -i "anoisesrc=c=brown:a=0.6:d=1:seed=8" -filter_complex \
 "[1]lowpass=f=500,afade=t=out:st=0.1:d=0.8[n];[0][n]amix=inputs=2:normalize=0,loudnorm=I=-20:TP=-3" $O public/sfx/gulp.wav
# Шипение выдавливаемой воды, 2 с.
$F -f lavfi -i "anoisesrc=c=white:a=0.6:d=2:seed=12" -af \
 "bandpass=f=2500:w=3000,afade=t=in:d=0.3,afade=t=out:st=1.2:d=0.8,loudnorm=I=-24:TP=-4" $O public/sfx/hiss.wav
# Глухой «бум» (падение автобуса), 0.7 с.
$F -f lavfi -i "sine=f=62:d=0.7" -f lavfi -i "anoisesrc=c=brown:a=0.8:d=0.7:seed=4" -filter_complex \
 "[0]afade=t=out:st=0.01:d=0.5:curve=exp[a];[1]lowpass=f=300,afade=t=out:st=0.0:d=0.25:curve=exp[b];[a][b]amix=inputs=2:normalize=0,loudnorm=I=-20:TP=-3" $O public/sfx/thud.wav
# «Дзынь» равновесия, 2 с.
$F -f lavfi -i "sine=f=1568:d=2" -f lavfi -i "sine=f=2093:d=2" -filter_complex \
 "[0][1]amix=inputs=2,afade=t=in:d=0.004,afade=t=out:st=0.02:d=1.9:curve=exp,aecho=0.6:0.4:120:0.25,loudnorm=I=-24:TP=-5" $O public/sfx/ding.wav
# Скрип открывающейся челюсти, 0.9 с.
$F -f lavfi -i "aevalsrc='0.6*sin(2*PI*(70+30*t)*t)*(1+0.6*sin(2*PI*23*t))':d=0.9:s=48000" -af \
 "lowpass=f=1200,afade=t=in:d=0.1,afade=t=out:st=0.5:d=0.4,loudnorm=I=-24:TP=-5" $O public/sfx/creak.wav
# Глухой «клац» челюсти / стук зуба, 0.4 с.
$F -f lavfi -i "anoisesrc=c=pink:a=1:d=0.4:seed=17" -f lavfi -i "sine=f=140:d=0.4" -filter_complex \
 "[0]bandpass=f=1400:w=1600,afade=t=in:d=0.002,afade=t=out:st=0.005:d=0.08:curve=exp[n];[1]afade=t=out:st=0:d=0.15:curve=exp[s];[n][s]amix=inputs=2:normalize=0,loudnorm=I=-18:TP=-2" $O public/sfx/clack.wav
# «Вжик» ножа, 0.6 с.
$F -f lavfi -i "anoisesrc=c=white:a=0.6:d=0.6:seed=19" -af \
 "highpass=f=2500,afade=t=in:d=0.35:curve=exp,afade=t=out:st=0.35:d=0.25,loudnorm=I=-24:TP=-4" $O public/sfx/swish.wav
# Мягкий щелчок появления иконки, 0.25 с.
$F -f lavfi -i "sine=f=880:d=0.25" -af "afade=t=in:d=0.003,afade=t=out:st=0.01:d=0.12:curve=exp,loudnorm=I=-26:TP=-6" $O public/sfx/tick.wav

# ── Звуки главы 3 ──
# «Писк» в ушах (перепонка), 1.6 с.
$F -f lavfi -i "sine=f=4200:d=1.6" -af "afade=t=in:d=0.05,afade=t=out:st=0.4:d=1.2,loudnorm=I=-30:TP=-8" $O public/sfx/ring.wav
# «Buzz»: щелчки ускоряются от 2 до 40 в секунду за 4 с и резко обрываются.
$F -f lavfi -i "aevalsrc='if(lt(mod(2*t+4.75*t*t\,1)\,0.015)\,1\,0)*(0.6+0.4*random(0))':d=4:s=48000" -af \
 "highpass=f=1500,lowpass=f=8000,aecho=0.6:0.3:40:0.2,loudnorm=I=-22:TP=-3" $O public/sfx/buzz.wav

# ── Звуки главы 7 ──
# Свист косаток: быстрые высокие глиссандо, 1.6 с.
$F -f lavfi -i "aevalsrc='0.5*sin(2*PI*(2200*t+1800*t*t-900*t*t*t))*(1-exp(-30*t))*exp(-1.2*t)':d=1.6:s=48000" -af \
 "highpass=f=900,aecho=0.6:0.4:120:0.3,loudnorm=I=-24:TP=-4" $O public/sfx/whistle.wav

ls -1 public/sfx

# Дыхание через регулятор акваланга: вдох (шипение клапана) + выдох (бурлящие пузыри), цикл 4 с.
$F -f lavfi -i "anoisesrc=c=pink:a=0.8:d=1.4:seed=31" -f lavfi -i "anoisesrc=c=brown:a=0.9:d=2.2:seed=32" -filter_complex \
 "[0]bandpass=f=2200:w=2600,equalizer=f=3400:t=q:w=4:g=6,afade=t=in:d=0.35,afade=t=out:st=0.9:d=0.5,volume=0.7[in];\
  [1]highpass=f=180,lowpass=f=1100,tremolo=f=13:d=0.95,afade=t=in:d=0.08,afade=t=out:st=0.9:d=1.3,adelay=1700|1700[out];\
  [in][out]amix=inputs=2:normalize=0,apad=whole_dur=4,aecho=0.6:0.3:90:0.2,loudnorm=I=-20:TP=-3" $O public/sfx/scuba-breath.wav

# Писк косатки: два коротких восходящих тона с обертоном и подводным эхом, 1.4 с.
$F -f lavfi -i "aevalsrc='if(lt(t,0.45),sin(PI*t/0.45)*(0.6*sin(2*PI*(2600*t+3200*t*t))+0.2*sin(4*PI*(2600*t+3200*t*t))),0)+if(between(t,0.6,0.95),sin(PI*(t-0.6)/0.35)*0.5*sin(2*PI*(3400*(t-0.6)+4200*(t-0.6)*(t-0.6))),0):s=48000:d=1.4'" -af \
 "aecho=0.7:0.4:70|160:0.3|0.15,lowpass=f=9000,loudnorm=I=-22:TP=-4" $O public/sfx/orca-squeak.wav

# Позывки косаток (имитация): «пульсирующие» тоны с обертонами, разный рисунок у двух «диалектов», ~6.5 с.
# Диалект A — восходящие позывки с изломом; диалект B — нисходящие короткие.
call() { # <выход> <выражение частоты от u (0..1)> <длительность> <старты через |>
	local expr="$2" d="$3"; local parts=""; local i=0
	for s in ${4//|/ }; do
		parts="$parts+if(between(t,$s,$s+$d),sin(PI*(t-$s)/$d)*(0.55*sin(2*PI*($expr)*(t-$s))+0.25*sin(4*PI*($expr)*(t-$s))+0.12*sin(6*PI*($expr)*(t-$s)))*(0.75+0.25*sin(2*PI*180*t)),0)"
	done
	$F -f lavfi -i "aevalsrc='0${parts}':s=48000:d=7" -af "aecho=0.7:0.45:80|190:0.3|0.18,highpass=f=300,lowpass=f=9000,loudnorm=I=-22:TP=-4" $O "public/sfx/$1"
}
call orca-calls-a.wav "(1200+900*((t-floor(t))))" 0.9 "0.2|1.9|3.4|5.0"
call orca-calls-b.wav "(2600-1100*((t-floor(t))))" 0.6 "0.3|1.2|2.6|3.5|4.9|5.8"
