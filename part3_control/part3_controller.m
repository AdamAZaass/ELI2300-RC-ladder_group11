clear;
clc;
close all;

%% Circuit parameters

R = 1000;
C = 0.1e-6;
tau = R*C;

s = tf('s');
G = 1/(tau^2*s^2 + 3*tau*s + 1);

%% Controller design

Kp = 9;
Ki = 10000;
Kd = 269e-6;
Tf = 10e-6;
N = (1+Kp)/Kp;

PI = Kp + Ki/s;
PD = Kp + Kd*s/(1+Tf*s);

%% Transfer functions

G_open = G;
G_PI = feedback(PI*G,1);
G_PD = N*Kp*feedback(G,PD);

disp('Uncontrolled System')
disp('             1')
disp('--------------------------')
disp('1e-8*s^2 + 0.0003*s + 1')

disp(' ')

disp('PI Control')
disp('             9*s + 10000')
disp('------------------------------------------')
disp('1e-8*s^3 + 0.0003*s^2 + 10*s + 10000')

disp(' ')

disp('PD Control')
disp('              0.0001*s + 10')
disp('------------------------------------------')
disp('1e-13*s^3 + 1.3e-8*s^2 + 0.000669*s + 10')

%% Step response

t = (0:1e-7:0.003)';

figure;
plot(t,2.4+step(0.2*G_open,t), ...
     t,2.4+step(0.2*G_PI,t), ...
     t,2.4+step(0.2*G_PD,t), ...
     'LineWidth',1.5);

hold on;
yline(2.6,'k--');
grid on;
title('Step Response');
xlabel('Time (s)');
ylabel('Voltage (V)');
legend('Uncontrolled','PI','PD','Reference');

%% Stability

disp('Uncontrolled Poles')
Poles_open = pole(G_open)

disp('PI Poles')
Poles_PI = pole(G_PI)

disp('PD Poles')
Poles_PD = pole(G_PD)

%% Performance

disp('Uncontrolled Performance')
Open_results = stepinfo(G_open)

disp('PI Performance')
PI_results = stepinfo(G_PI)

disp('PD Performance')
PD_results = stepinfo(G_PD)

%% Voltage limits

UPI = feedback(PI,G);
UPD = N*Kp*feedback(1,G*PD);

uPI = step(2.5*UPI,t);
uPD = step(2.5*UPD,t);

figure;
plot(t,uPI,t,uPD,'LineWidth',1.5);

hold on;
yline(5,'r--');
yline(0,'r--');
grid on;
title('Control Voltage');
xlabel('Time (s)');
ylabel('Voltage (V)');
legend('PI','PD','Upper limit','Lower limit');

disp('Maximum Voltage (V)')
Max_PI = max(uPI)
Max_PD = max(uPD)

%% Noise sensitivity

rng(1);
noise = 0.01*randn(size(t));

noisePI = lsim(-feedback(PI,G),noise,t);
noisePD = lsim(-feedback(PD,G),noise,t);

figure;
plot(t,noisePI,t,noisePD);
grid on;
title('Noise Sensitivity');
xlabel('Time (s)');
ylabel('Voltage (V)');
legend('PI','PD');