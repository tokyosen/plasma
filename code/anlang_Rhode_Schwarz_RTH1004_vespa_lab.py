# -*- coding: utf-8 -*-
"""
Created on  2020 Oct 07 

@author: Luigi Cordaro
"""
import struct
import numpy as np
import matplotlib.pyplot as plt
# import easygui
import os
import sys
# import time
from scipy.optimize import curve_fit
import scipy.signal
import matplotlib
import PIL
from matplotlib.widgets  import RectangleSelector
from math import log10, floor
from scipy import misc

import tkinter as tk
from tkinter import filedialog

plt.close('all')



matplotlib.rcParams.update({'font.size': 22})
plt.rcParams['axes.linewidth'] = 2

# Define dictionaries we need to store the variables calculated in the functions
p0_fit={}
p0_fit['Te']=''
p0_fit['Isi']=''
p0_fit['Vf']=''
p0_fit['R']=''



params={}
params['Te']=''
params['ne']=''
params['Vf']=''
params['Vp']=''
params['Is']=''
params['R']=''

fit_params={}
fit_params['Te']=''
fit_params['ne']=''
fit_params['Is']=''
fit_params['Vf']=''
fit_params['Vp']=''
fit_params['R']=''

best_fit={}
best_fit['Te']=''
best_fit['ne']=''
best_fit['Is']=''
best_fit['Vf']=''
best_fit['Vp']=''
best_fit['R']=''
best_fit['xmin']=''
best_fit['xmax']=''

def round_sig(x, sig=4):#arrotonda alle prime quattro cifre significative
    return round(x, sig-int(floor(log10(abs(x))))-1)

def readYoko(filename):
    import numpy as np

    f = open(path_header+'.csv', 'r')
    lines = f.readlines()
    f.close()
    
    # print("Reading header file", path_header+'.HDR')    
    # if lines[0] != '//YOKOGAWA ASCII FILE FORMAT\n':
    #     print("Error in Yokogawa header file.")

    lines = lines[22:]   
    time=np.zeros(len(lines))
    V=np.zeros(len(lines))
    I=np.zeros(len(lines))
    
    for i in np.arange(len(lines)):
        line=lines[i]
        col=line.split(',')
        time[i]=col[0]
        V[i]=col[1]
        I[i]=col[2]
    return time,V,I


def langmuirCharacteristic4par(V, Te, Is, Vf, R): # Curve for fitting
    import numpy as np
    try:
        fit=Is*(1.+R*(V-Vf))*(np.exp((V-Vf)/Te)-1.)
    except:
        print('error on determining fit of Langmuir characteristic...')
        fit=np.zeros(len(V))
    return fit
    
def smooth(y, box_pts):
    box = np.ones(box_pts)/box_pts
    y_smooth = np.convolve(y, box, mode='same')
    return y_smooth
    
         
def run_fit(x,y, Vf):  
    
    
        dx=np.where((x >= x.min()) & (x < x.min()+(x.max()-x.min())*0.1))[0]
        yp=y[dx].min()
        # p0 = [1., y[0], Vf, 0.01]
        
        p0 = [1., yp, -6, 0.01]
        print('Vf',Vf)
        
        try:
            popt, pcov = curve_fit(langmuirCharacteristic4par, x, y, p0=p0, method='lm',maxfev=5000)
    #        perr = np.sqrt(np.diag(pcov))
            print('popt',popt)
            Te = popt[0]
            Is = popt[1]
            Vf = popt[2]
            R = popt[3]
            
            e = 1.6022e-19
            mp = 1.67E-27
            me = 9.1e-31
            #diam=0.8 #mm
            #lungh=6 #mm
            #area=6*np.pi*4.64+np.pi*(6**2)/4.  #sq. mm
            #area=np.pi*(diam/2)**2+np.pi*diam*lungh
            # area=30 #mm**2
            area=30 #mm2
            atomic_mass = {'Hydrogen': '1', 'Helium': '4', 'Nitrogen': '14', 
                                'Argon': '39.9', 'Xenon':  '131.3'}
            mi = mp * float(atomic_mass['Argon'])
            alpha = 0.5*(np.log(mi/(2*np.pi*me))+1.)
            # print('area',area)
            # print('mi',mi)
            # print('alpha',alpha)
            try:
                cs = np.sqrt(e*Te/mi)
                n = abs(2*Is/(e*cs*area*1E-6))
            except:
                n = 0.
            Vp = Vf + alpha*Te
            
            fit_params['Te']=Te
            fit_params['ne']=n
            fit_params['Is']=Is
            fit_params['Vf']=Vf
            fit_params['Vp']=Vp
            fit_params['R']=R
            # return Te,n,Is,Vf,Vp,R
        except:
            print('error on curve_fit: max number of iteractions reached')
    

def selection_and_analysis(eclick, erelease):
    # This function is used for the "manual analysis"
    # It receives the rectangle that defines the area of analysis for the probe i;
    # then perform the fit and calculate the parameters that are stored in the dictionary params
    x1, y1 = eclick.xdata, eclick.ydata
    x2, y2 = erelease.xdata, erelease.ydata
    mask= (xdata > min(x1,x2)) & (xdata < max(x1,x2)) & \
          (ydata > min(y1,y2)) & (ydata < max(y1,y2))
    xmasked = xdata[mask]
    ymasked = ydata[mask]
    
    
    if len(xmasked) > 0:
        xmax = np.maximum(x1,x2)
        xmin = np.minimum(x1,x2)
        ymax = ymasked.max()
        tx = "xmin: {:.3f}, xmax {:.3f}".format(xmin,xmax)
#        point.set_data([xmin],[ymax])
#        text.set_text(tx)
#        text.set_position((xmin,ymax))
#        fig.canvas.draw_idle()
     
        #analisi dati
        
        try:
            Vf1 = V[np.where(I >= 0.)][0]
            Vf2 = V[np.where(I <= 0.)][-1]
            Vf = (Vf1 + Vf2) / 2.
        except:
            Vf = 0.
        
        run_fit(xmasked, ymasked, Vf)        
        
        tx = "Te: {:.3f}, ne: {:.3e}, Is {:.3e}\n,Vf: {:.3f}, Vp: {:.3f},R {:.3f}".format(fit_params['Te'],fit_params['ne'], fit_params['Is'],fit_params['Vf'],fit_params['Vp'],fit_params['R'])
#        point.set_data([xmin],[ymax])
        text.set_text(tx)
        text.set_position((xmin,ymax))
        fig.canvas.draw_idle()
        
        sel = ((V >= xmin) & (V <= xmax))
        fit=langmuirCharacteristic4par(V[sel], fit_params['Te'], fit_params['Is'],fit_params['Vf'],fit_params['R'])
        params['Te']=fit_params['Te']
        params['ne']=fit_params['ne']
        params['Is']=fit_params['Is']
        params['Vf']=fit_params['Vf']
        params['Vp']=fit_params['Vp']
        params['R']=fit_params['R']
       
        print("Premi P se vuoi salvare i parametri di plasma")
        plot_linea,=ax.plot(V[sel], fit,'-',color='red')    
        print('linee',ax.lines)
        try:
            if ax.lines[7]:
                ax.lines[6].remove()
                print('linea rimossa')
        except:
            print('***')   
        return 




zeri='00000'
#try:
#    address
#except:

 
#################################      LETTURA FILE     ############################################
 
    
print('select file on dialog window')
# address = easygui.fileopenbox()

#address ='C:\\Users\\cordaro\\Desktop\\Magnetron_2023\\L_00121.wvf'
root = tk.Tk()
root.withdraw()

address = filedialog.askopenfilename(
    title="Seleziona il file CSV",
    filetypes=[("CSV files", "*.csv")]
)

root.destroy()

drive, path = os.path.splitdrive(address)
path, filename = os.path.split(path)
name, file_extension = os.path.splitext(filename)
path_header=name

if __name__ == "__main__":
    print("sig, t = readYoko(fileName)")
    
# time,V,I=readYoko(filename)
time,V,I=readYoko(address)

R=100  #resistenza di shunt per la misura di corrente
I=I/R


############################## ANALISI LANGMUIR  #####################################
plt.ion()
f2, (ax1, ax2) = plt.subplots(2,figsize=(16,8))

ax1.plot(V,I,'k')
ax1.set_xlabel('V [V]')
ax1.set_ylabel('I [A]')

ax2.plot(time,V,'m')
ax2.set_xlabel('t [s]')
ax2.set_ylabel('V [V]')
f2.legend()
print("Seleziona istante iniziale e finale per definire il range per l'analisi")
punti=plt.ginput(2)
x=np.asarray(punti)
xi=x[0,0]
xf=x[1,0]
if (xi > xf):
    xi=x[1,0]
    xf=x[0,0]
    
ax2.axvline(xi)
ax2.axvline(xf)

# Signal in the time range selected
q= (time >= xi) & (time <= xf)
I=I[q]
V=V[q]
V1=V.min()
V2=V.max()
t=time[q]
plt.close(f2)

d_sort=np.argsort(V)
xdata=V[d_sort]
ydata=I[d_sort]
V=xdata
I=ydata
# as4.plot(V,I)

fig5,ax5=plt.subplots(figsize=(16,8))
dx =V[1]-V[0]

ist1=(V[I<0].max()-V[I<0].min())/5.+V[I<0].min()
ist2=(V[I<0].max()-V[I<0].min())*4/5.+V[I<0].min()

ax5.plot(V,I,'.')
ax5.axvline(ist1)
ax5.axvline(ist2)
ax5.plot(V,I,'r')

plt.close('all')

fig, ax = plt.subplots(figsize=(16,8))
# fig, (ax, ax2) = plt.subplots(2,figsize=(16,8))
line, = ax.plot(V, I,'.')
#ax.set_ylim([-0.0003, max(I)])
if (min(I)<0):
    minI=min(I)-(I.max()-I.min())/8
else:
    print("Saturazione ionica non negativa! Analisi non valida")
    sys.exit(0)
ax.set_ylim([minI, max(I)])
ax.set_xlim([min(V), max(V)])
ax.axhline(0)
ax.set_xlabel('Voltage [V]')
ax.set_ylabel('Current [A]')
plt.title(filename)
point, = ax.plot([],[], marker="o", color="pink")
text = ax.text(0,0,"")
print(ax.lines)


def toggle_selector(event,params):
    print(' Key pressed.')
            
# R=0
rs = RectangleSelector(ax, selection_and_analysis,
                          useblit=False, button=[1], 
                        minspanx=5, minspany=5, spancoords='pixels', 
                        interactive=True)

# toggle_selector.RS = RectangleSelector(ax, selection_and_analysis,
#                        drawtype='box', useblit=False, button=[1], 
#                        minspanx=5, minspany=5, spancoords='pixels', 
#                        interactive=True)


#plt.connect('key_press_event', lambda event: toggle_selector(event,params))

# input("Premi per continuare")
plt.show(block=True)
