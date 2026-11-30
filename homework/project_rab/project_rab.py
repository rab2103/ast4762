# Robyn Baumann
# AST 4762 Final Project
# November 13, 2026

# import libraries
import os
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
from scipy.stats import binned_statistic
from astropy.io import fits
import matplotlib.ticker as ticker
from project_rab_support_functions import *
from gaussian import *

# Problems 1-2 and done, notes in log.

# problem 3: 
print("Problem 3:") 

# create variables for reading the spitzer files
data_dir = './transit/'
fext     = '.fits'

# indexing variables
frameind, obs_time, med_val, cy, cx, wid = 0, 1, 2, 3, 4, 5 
flux, normflux, avg_sky, nbadpix = 6, 7, 8, 9
nparams = 10

# data set info
first_set = 187 
last_set = 686
check_ds9 = True

# photometry info
width_guess  = (3,3)
center_guess = (15, 14)
height_guess = 2000
main_g       = width_guess, center_guess, height_guess

# companion star variables 
comp_wg = (2,2)
comp_cg = (6,9)
comp_hg = 250
comp_r  = 3
comp_g  = comp_wg, comp_cg, comp_hg

# histogram variables
nbins = 500

# picks for the contact frames:
contact1 = 10049
contact2 = 12960
contact3 = 21956
contact4 = 24913

# radius calculation 
r_star     = 0.779 # Rsun
r_star_err = 0.052 # Rsun

# print the name of the data directory
print('The data directory is:', data_dir)

# problem 4 done in support function file, now prob 5 to run it:
print("Problem 5:")

# read and store the data
data, params = read_data(data_dir, first_set, last_set)

# checks, only runs if variable in set to true
if check_ds9 == True:
    # check for blank frames
    blank_frames = np.where(np.all(data == 0, axis=(1, 2)))[0]
    print("Blank (all-zero) frames found:", len(blank_frames))
          # said there were none

    # select a few frames to inspect, first, middle, last
    for idx in [0, 16000, 31999]:
        fits.writeto(f"temp_frame_{idx}.fits", data[idx], overwrite=True)
    # opened all 3 files, had to change scale to spot companion

    # skim sections of frames in DS9 created sub-cube of sampled frames 
    skim_cube = data[::250]  # 128 evenly spaced frames across the whole observation
    fits.writeto("temp_skim_cube.fits", skim_cube, overwrite=True)
    # played through the frames, everything looks good and the location is 
    # generally the same, some fluctuations in flux, but general 4 central pixels 
    # are all the same, yay!

# problem 6: boolean mask, set data = 0
print('Problem 6:')
mask = np.ones(data.shape, dtype=bool)
data[np.where(mask != True)] = 0

# problem 7:
print('Problem 7:')

# find median value of each frame (axis 1 and 2)
median = np.median(data, axis=(1, 2))

# save to params
params[:, med_val] = median

# subtract from data
data -= median.reshape(len(data), 1, 1) 

#plot it
plt.plot(params[:, frameind], params[:, med_val])
plt.title('Median Background vs. Frame Number')
plt.xlabel('Frame Number')
plt.ylabel('Median Background')
plt.show()

# Problem 8 write sigrej function, then problem 9 apply it
print('Problem 8-9:')

# reshape new data to apply sigrej without loops to the sets of 64
nsets    = len(data) // 64
nframes  = 64
ny, nx   = data.shape[1] , data.shape[2]
sig_data = data.reshape(nsets, nframes, ny, nx)
sig_mask = mask.reshape(nsets, nframes, ny, nx)

# send to  sigrej
new_sig_mask = sigrej(sig_data, (5.0,5.0,5.0), mask=sig_mask, axis=1)

# copies form testing, commented out now that testing is done
#copy_mask = mask.copy()
#copy_data = data.copy()

mask[:] = new_sig_mask.reshape(data.shape)
data[np.where(mask != True)] = 0

# to test sig rej, created copies and asked Gemini for a way to check number of 
# pixels effected, below are those lines, commented out 
#zero_pixels = np.sum(data == 0)
#total_pixels = data.size

#print(f"Zero pixels: {zero_pixels} / {total_pixels} ({100 * zero_pixels / total_pixels:.4f}%)")
#print(f"Masked False pixels: {np.sum(~mask)}")
# Output: Zero pixels: 2673 / 32768000 (0.0082%)
#Masked False pixels: 2665

# plot pixels vs frame number
bad_pix    = np.sum(mask==False, axis=(1,2))
bad_frames = np.arange(len(bad_pix))

plt.plot(bad_frames, bad_pix)
plt.title('Number of Bad Pixels per Frame')
plt.xlabel('Frame Number')
plt.ylabel('Number of Bad Pixels')
plt.show()

# problem 10:
print('Problem 10:')

# loop to find center, save to params
for f in range(len(data)):
    width, center, h, err = fitgaussian(data[f], guess=(width_guess, center_guess, height_guess))
    params[f][cy] = center[0]
    params[f][cx] = center[1]
    params[f][wid] = (width[0] + width[1]) / 2
    width_guess, center_guess, height_guess = width, center, h

# print centers vs. frames
fig, [ax_x, ax_y] = plt.subplots(ncols=1, nrows=2, sharex=True, figsize=(10, 6))
ax_x.plot(params[:,frameind], params[:,cx], ls='', marker = '.')
ax_y.plot(params[:,frameind], params[:,cy], ls='', marker = '.')

#labels
ax_x.set_title('Centers in each frame')
ax_y.set_xlabel('Frame number')
ax_x.set_ylabel('Location in x')
ax_y.set_ylabel('Location in y')

# ticks 
plt.minorticks_on()
ax_x.xaxis.set_minor_locator(ticker.MultipleLocator(1000))
ax_x.yaxis.set_minor_locator(ticker.MultipleLocator(0.1))
ax_y.xaxis.set_minor_locator(ticker.MultipleLocator(1000))
ax_y.yaxis.set_minor_locator(ticker.MultipleLocator(0.1))
ax_x.tick_params( which='major', axis="both", labelsize=8, length = 6 , direction = 'in' )
ax_y.tick_params( which='major', axis="both", labelsize=8, length = 6 , direction = 'in' )
ax_x.tick_params( which='minor', axis="both", length = 3 , direction = 'in' )
ax_y.tick_params( which='minor', axis="both", length = 3 , direction = 'in' )


plt.tight_layout()
plt.show()

#investigated the jump around 17000, the center did in fact jump up and to the left by 1-2 pixels
#skim_cube = data[17000:17250]  
#fits.writeto("temp_skim_cube2.fits", skim_cube, overwrite=True)

# investigated jump in bad pixels:Nothing appeared suspicious, may do more checks later for this frame
#skim_cube = data[17900:18250]  
#fits.writeto("temp_skim_cube3.fits", skim_cube, overwrite=True)

# problem 11:
print('Problem 11:')

# need to find center location of companion, suggested taking mean of all data
find_comp_data = np.nanmedian(data, axis=0)
main_w, main_c, main_h, main_err = fitgaussian(find_comp_data, guess=main_g)

# mask out main star
main_star_disk = disk(6, main_c, data[0].shape)
find_comp_data[np.where(main_star_disk == True)] = 0
#plt.imshow(find_comp_data) woohoo! Can see it

# find center
comp_w, comp_c, comp_h, comp_err = fitgaussian(find_comp_data, guess=comp_g)

# distance from main star
dy = main_c[0] - comp_c[0]
dx = main_c[1] - comp_c[1]

# print
print('The x offset of the companion star is', dx)
print('The y offset of the companion star is', dy)

# loop to update mask to block companion star
for frame in range(len(data)):
    # since comp is down and left need to subtract
    comp_x_loc = params[frame][cx]-dx
    comp_y_loc = params[frame][cy]-dy

    # get disk
    comp_disk = disk(comp_r, (comp_y_loc, comp_x_loc), mask[frame].shape)

    #update mask
    mask[frame] = mask[frame] & (~comp_disk)

# adjust data
data[np.where(mask != True)] = 0

# problem 12 - 13
print('Problem 12 + 13:')

# calc average width and  use it to determine radii
avg_wid = np.mean(params[:, wid])
aper_r  = avg_wid * 3
inner_r = avg_wid * 5
outer_r = avg_wid * 8

for n in range(len(data)):
    cent = params[n][cy] , params[n][cx]
    fl, a_sky, nbad_pix = apphot(data[n], mask[n], aper_r, inner_r, outer_r, cent)
    params[n][flux]    = fl
    params[n][avg_sky] = a_sky
    params[n][nbadpix] = nbad_pix

# problem 14: 
print('Problem 14:')

# get data for graph with no bad frames
good_frames = params[:, nbadpix] == 0
frames = params[:, frameind]
flux_graph = params[:, flux] 

# print flux vs. frames
fig, ax = plt.subplots(figsize=(10, 6))
ax.plot(frames[good_frames], flux_graph[good_frames], ls='', marker='.')

#labels
ax.set_title('Flux before Removing Outiers')
ax.set_xlabel('Frame number')
ax.set_ylabel('Flux')

# ticks 
plt.minorticks_on()
ax.xaxis.set_minor_locator(ticker.MultipleLocator(1000))
ax.yaxis.set_minor_locator(ticker.MultipleLocator(25))
ax.tick_params( which='major', axis="both", labelsize=8, length = 6 , direction = 'in' )
ax.tick_params( which='minor', axis="both", length = 3 , direction = 'in' )
plt.grid(True)
plt.show()

#extra_bad = np.where(params[:,nbadpix] > 1)
#print(extra_bad): (array([ 1829, 24961, 27367]),)

# check for flux outliers

# near frames 17000 there was a shift, can see it in flux graph too, so lets remove those
for f in range(16000, 18000):
    if flux_graph[f] > 7600:
        params[f][nbadpix] = -1
        # print(f) - removed 9: 17024, 17040, 17044-17049, 17811

# see if there are any outliers from average sky
avsky    = np.mean(params[good_frames, avg_sky])
low_sky  = avsky * 0.75
high_sky = avsky * 1.25

for j in range (len(params)):
    if params[j][avg_sky] > high_sky:
        params[j][nbadpix] = -1
        # print(j) - removed 1: 7849
    if params[j][avg_sky] < low_sky:
        params[j][nbadpix] = -1
        #print(j) - removed 2: 17026, 17041
    # outlier flux far above
    if params[j][flux] > 7780:
        params[j][nbadpix] = -1
        #print(j) - removed 5: 5951,6672,7849,26860,29717

#outlier flux, far below
for k in range(0,10000):
    if params[k][flux] < 7500:
        params[k][nbadpix] = -1
        #print(k) - removed 5: 803,1392,1829,4719,9584

for z in range (25000, 32000):
    if params[z][flux] < 7500:
        params[z][nbadpix] = -1
        # print(z) - removed 3: 27367, 27929,30561

# get data for graph with no bad frames
frames = params[:, frameind]
flux_graph = params[:, flux] 

# graph flux vs. frames
fig, ax = plt.subplots(figsize=(10, 6))
ax.plot(frames[good_frames], flux_graph[good_frames], ls='', marker='.')

#labels
ax.set_title('Flux After Removing Outiers')
ax.set_xlabel('Frame number')
ax.set_ylabel('Flux')

# ticks 
plt.minorticks_on()
ax.xaxis.set_minor_locator(ticker.MultipleLocator(1000))
ax.yaxis.set_minor_locator(ticker.MultipleLocator(25))
ax.tick_params( which='major', axis="both", labelsize=8, length = 6 , direction = 'in' )
ax.tick_params( which='minor', axis="both", length = 3 , direction = 'in' )
plt.grid(True)
plt.show()

# inspect bad frames:
# get data for graph with no bad frames
#bad_frames = np.where(params[:,nbadpix] != 0)

# cube to inspect:
#skim_cube = data[bad_frames]  # 128 evenly spaced frames across the whole observation
#fits.writeto("temp_skim_cube4.fits", skim_cube, overwrite=True)

#print(bad_frames) comments for each in log

# problem 15: bin the data
print('Problem 15:')

# use scipy to bin the data:
flux_hist, bin_edges, bin_num = binned_statistic(frames[good_frames], flux_graph[good_frames], statistic="mean", bins=nbins)

# bin array
use_bins = (bin_edges[:-1] + bin_edges[1:]) / 2

# plot the data
fig, ax = plt.subplots(figsize=(10, 6))
ax.plot(use_bins, flux_hist, ls='', marker='.')

# labels
ax.set_title('Binned Flux Data')
ax.set_xlabel('Frame number')
ax.set_ylabel('Flux')

# ticks 
plt.minorticks_on()
ax.xaxis.set_minor_locator(ticker.MultipleLocator(500))
ax.yaxis.set_minor_locator(ticker.MultipleLocator(10))
ax.tick_params( which='major', axis="both", labelsize=8, length = 6 , direction = 'in' )
ax.tick_params( which='minor', axis="both", length = 3 , direction = 'in' )

plt.show()

# Problem 16 : identify times
print('Problem 16:')

#lets use math to identify a frame
#i_flux = np.mean(flux_hist[:100])
#print(i_flux)
#print(frames[np.where(flux_hist<i_flux)]) # bin 158 starts and 386 ends
#m_flux = np.median(flux_hist[np.where(flux_hist < 7490)])
#print(m_flux)
#print(frames[np.where(flux_hist < m_flux)]) # bin 202 to bin 341

# multiply back to get frame data
# multiplier = 32000/500
# contact1 = multiplier * 158 # 10112
# contact2 = multiplier * 202 # 12928
# contact3 = multiplier * 343 # 21952
# contact4 = multiplier * 388 # 24832

# contacts = [contact1, contact2, contact3, contact4]
# print(contacts)

# Regraph the base data and add in the target contacts to play with
#good_frames = np.where(params[:, nbadpix] == 0)[0]
#frames = params[:, frameind]
#flux_graph = params[:, flux]

#good_x = frames[good_frames]
#good_y = flux_graph[good_frames]

# Approximate contact frame numbers, started with above frames
#target_contacts = [
#    10049,
#    12960,
#    21956,
#    24913,
#]

# Snap each target to the nearest available good frame so we get valid (x, y) pairs
# Gemini was used to write the following lines (Prompt: help me plot these contacts onto 
# the existing graph code and fed it the code from last histogram)
#contact_indices = [good_frames[np.argmin(np.abs(good_x - c))] for c in target_contacts]
#contact_x = frames[contact_indices]
#contact_y = flux_graph[contact_indices]

# Graph flux vs. frames
#fig, ax = plt.subplots(figsize=(10, 6))
#ax.plot(good_x, good_y, ls='', marker='.', markersize=3, label='Good frames')
#ax.plot(contact_x, contact_y, ls='', marker='o', markersize=7, color='red', label='Contacts')

# Labels
#ax.set_title('Flux After Removing Outliers')
#ax.set_xlabel('Frame number')
#ax.set_ylabel('Flux')

# Ticks
#plt.minorticks_on()
#ax.xaxis.set_minor_locator(ticker.MultipleLocator(1000))
#ax.yaxis.set_minor_locator(ticker.MultipleLocator(25))
#ax.tick_params(which='major', axis='both', labelsize=8, length=6, direction='in')
#ax.tick_params(which='minor', axis='both', length=3, direction='in')
#ax.legend()
#plt.grid(True)
#plt.show()

# picks for the contact frames:
contact1 = 10049
contact2 = 12960
contact3 = 21956
contact4 = 24913

# print it off
print('The start of the transit is estimated to be in frame', contact1)
print('The frame where it is estmated that the planet is fully in front of the star is', contact2)
print('The frame that is estimated to be start of egress is', contact3)
print('The end of the transit is estimated to be in frame', contact4)

# problem 17:
print('Problem 17:')

# want to fit a parabola for data outside of curve, mask data to be used
parab_mask = (params[:, frameind] < contact1) | (params[:, frameind] > contact4)
parab_mask = parab_mask & good_frames
t0 = params[0, obs_time]
parab_time = params[parab_mask, obs_time] - t0
parab_flux = params[parab_mask, flux]

# use polyfit to get coefficients
coeffs, cov = np.polyfit(parab_time, parab_flux, deg=2, cov=True)
a, b, c = coeffs
a_err, b_err, c_err = np.sqrt(np.diag(cov))

# get y-fit
parab_fit = np.polyval(coeffs, (params[:, obs_time] - t0))

# noramlize the flux
params[:, normflux] = params[:, flux] / parab_fit
norm_graph = params[:, normflux]

# plot the normalized data for good frames
fig, ax = plt.subplots(figsize=(10, 5))
ax.plot(frames[good_frames], norm_graph[good_frames], ls='', marker='.')
ax.set_title('Ramp-Normalized Light Curve')
ax.set_xlabel('Frame Number')
ax.set_ylabel('Normalized Flux')

# ticks 
ax.minorticks_on()
ax.xaxis.set_minor_locator(ticker.MultipleLocator(500))
ax.yaxis.set_minor_locator(ticker.MultipleLocator(0.002))
ax.tick_params( which='major', axis="both", labelsize=8, length = 6 , direction = 'in' )
ax.tick_params( which='minor', axis="both", length = 3 , direction = 'in' )
ax.set_ylim(0.95, 1.03)
plt.tight_layout()
plt.show()

# problem 18
print('Problem 18:')

# pick out the frames to use 
snr_frames = (params[:, frameind] >= (contact4 + 50)) & (params[:, frameind] < (contact4 + 150 ))
snr_frames = snr_frames & good_frames

# plot to see if it looks straight and flat
#fig, ax = plt.subplots(figsize=(10, 5))
#ax.plot(frames[snr_frames], norm_graph[snr_frames], ls='', marker='.')
#plt.show()
#looks fairly evenly spread around 1.0 and flat

# calculate the standard deviation
snr_med = np.mean(params[snr_frames, normflux])
snr_std = np.std(params[snr_frames, normflux])
snr_num = snr_med / snr_std

print('SNR per frame is', snr_num)

# Problem 19:
print('Problem 19:')

# make masks
stellar_frames = good_frames & parab_mask
transit_frames = good_frames & (params[:,frameind]>contact2) & (params[:,frameind]<contact3)

# find the average values
norm_flux = params[:, normflux]
transit_flux = norm_flux[transit_frames]
stellar_flux = norm_flux[stellar_frames]

# calc averages
transit_avg = np.mean(transit_flux)
stellar_avg = np.mean(stellar_flux)

# find the errors
transit_err = np.std(transit_flux, ddof=1) / np.sqrt(len(transit_flux))
stellar_err = np.std(stellar_flux, ddof=1) / np.sqrt(len(stellar_flux))

print('Average Normalized Transit Flux: {:.5f} +/- {:.5f}'.format(transit_avg, transit_err))
print('Average Normalized Stellar Flux: {:.5f} +/- {:.5f}'.format(stellar_avg, stellar_err))

# calc flux ratio and error
flux_ratio = transit_avg / stellar_avg
ratio_err  = flux_ratio * np.sqrt((transit_err/transit_avg)**2 + (stellar_err/stellar_avg)**2)

print('Flux Ratio: {:.5f} +/- {:.5f}'.format(flux_ratio, ratio_err))

# planet to star area ratio
area_ratio = 1 - flux_ratio
print('Area Ratio: {:.5f} +/- {:.5f}'.format(area_ratio, ratio_err))

# problem 20 - variables in variable section
print('Problem 20:')

# calculate radius and error
r_planet   = r_star * area_ratio
df_drs = np.sqrt(ratio_err)
df_dfd = 0.5 * r_star * (ratio_err)**(-1/2)
r_plan_err = np.sqrt( (df_drs * r_star_err)**2 + (df_dfd * ratio_err)**2 )

print('Planetary Radius: {:.5f} +/- {:.5f} Rsun'.format(r_planet, r_plan_err))
