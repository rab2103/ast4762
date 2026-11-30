"""This is the support function library for project_rab in AST4762.

It contains the functions: 
    'read_data' which intakes a data directory that contains fits
    science files and the start and end points (given based on the 
    count inthe name of the file) for the files to be processed and 
    returns an array of the data and an array of the parameters of
    the file data.

    'sigrej' which takes in a data set and finds the indices of 
    values not within the desired multiples of standard 
    deviation. These indices are then returned as a boolean mask.

    'disk' which creates a 2D mask array with the image of a disk. 
    Pixels in the image will have a value of True for each pixel whose
    center is within a certain radius of a given position, and False
    elsewhere.

    'apphot' which perfoms aperture photometry on an image. It will 
    intake an image and the desired parameters for the photometry
    and return the stellar flux and average sky values.
"""
# necessary libraries
import numpy as np
from astropy.io import fits
import os

def read_data(data_dir, set_start, set_end):
    """This function takes in an image and performs aperature 
    photometry, returning the stellar flux, average sky value, and 
    number of bad pixels as a tuple.

    Within this function, a mask will be created for the sky annulus 
    and the aperture of the star using the disk() function. 
    
    Parameters
    ----------
    data_dir: string
        the string containing the directory path tot the data

    set_start: integer
        the number for the exposure count of the first fits file
        to be processed

    set_start: integer
        the number for the exposure count of the last fits file
        to be processed (inclusive)
         
    Returns
    -------
    data : 3D array
        this is a 3D array of the data cube from each Spitzer
        fits file. It contains 64 frames of 2x2 data

    params : 2D array
        this is 

    Examples
    --------
    >>>
    
    Revisions
    ---------
    2026-11-13 ro235529@ucf.edu created the file and function
    """
    # variable for extension
    fext = '.fits'

    # list to store data
    objfile = []
    
    # read in data and store
    for i in range(set_start, set_end + 1):
        for filename in os.listdir(data_dir):
            # suggestion from gemini to prevent the same file being added mult. times
            parts = filename.split('_')
            if filename.endswith('_2_bcd' + fext) and parts[3] == f"{i:04d}":
                objfile.append(filename)

    # make sure data is in alphabetical/number order
    objfile.sort()

    # read one of the objects and assign to x and y
    nframe, ny, nx = fits.getdata(data_dir + objfile[0]).shape
    nobj = len(objfile)

    #part a: print number of frames and c number of sets
    print("Number of frames in a subarray set:", nframe)

    #create indices for each header
    frame_num, obs_time, med_val, cy, cx, width = 0, 1, 2, 3, 4, 5 
    flux, normflux, avg_sky, nbadpix = 6, 7, 8, 9
    nparams = 10
    
    # create array to hold all the data and header
    data = np.zeros( (nobj*nframe, ny, nx), dtype = np.float64 )
    params = np.zeros((nobj*nframe, nparams), dtype = np.float64 )

    # part b: print shape & c: print set numbers
    print("The data cube shape is", data.shape)
    print("The parameters shape is", params.shape)
    print("The first subarray set number is", set_start)
    print("The total number of sets is", set_end - set_start + 1)

    # populate the arrays
    for i in range(nobj):
        # data info
        info, hdr  = fits.getdata(data_dir + objfile[i], header=True)
        start = i * nframe
        end   = start + nframe
        data[start:end, :, :] = info

        # header time info, convert into days
        initial_t = hdr['MJD_OBS'] + (0.5 * hdr['EXPTIME']) / 86400.0
        dt = hdr['FRAMTIME'] / 86400.0

        # Subsequent frames in the set are separated by FRAMTIME
        params[start:end, obs_time] = initial_t + np.arange(nframe) * dt

        # print the date of every 10th file
        if i % 10 == 0:
            print(objfile[i], hdr['DATE_OBS'])

        # store frame number
        params[start:end, frame_num] = np.arange(start, end)

    return data, params

def sigrej(data, rej_req, mask=None, axis=1):
    """This function takes in a data set and finds the indices of 
        values not within the desired multiples of standard deviation.

    This fucntion will calculate the mean of the given data, find
    where the data fits within the provided multiples of standard
    deviation, and return a boolean mask for the good indices of 
    data.

    Parameters
    ----------
    data : array_like
        data should be the array of data you want clipped

    rej_req: tuple
        the length of the tuple should be the number of times the 
        function should clip the data, with the value in each place
        the multiples od the standard deviation to clip by

    mask: boolean array, {'True', 'False'}, optional
        This array should contain only boolean values and match the 
        size of the data array. Any False in the array will first be
        cut from the data before clipping by the standard deviation.
        This is optional, and is set to None if no mask is provided.

    axis: integer, optional
        This integer represents the axis along which the median will
        be taken. Default value is 1.
        
    Returns
    -------
    new_mask : boolean array, {'True', 'False'}
        the array of the indices that match the desired clipping

    Examples
    --------
    >>> a = np.array([1,1,1,1,1,2,2,3,3, 12, 44])
    >>> indices = np.ones(len(a), dtype=bool)
    >>> indices[2] = False
    >>> new_ind = sigrej(a,(1., 1., 1.),indices)
    >>> print(new_ind)
    [ True  True False  True  True  True  True False False False False]
    
    Revisions
    ---------
    2026-09-26 ro235529@ucf.edu created the file and function
    2026-11-24 ro235529@ucf.edu updated the file to work 
               change len(data) to data.shape
               addedd error is shapes did not match
               brought clipped = data[new_mask] out of if
               adjusted the default for mask
    2026-11-27 ro235529@ucf.edu updated the file for project
                added an axis for the median combination
                ensure clipped kept dimensions of data
    """
    # create mask if not provided
    if mask is None:
        new_mask = np.ones(data.shape, dtype=bool)
    else:
        new_mask = np.array(mask, dtype=bool, copy=True)
        if new_mask.shape != data.shape:
            raise ValueError("mask must have the same shape as data")

    # create array for the clipped data
    clipped = np.where(new_mask, data, np.nan)
    
    # create loop to run desired number of times
    for i in range(len(rej_req)):

        #calculate standard deviation and mean
        med = np.nanmedian(clipped, axis=axis, keepdims=True)
        st_dev = np.sqrt(np.nanmean((clipped - med)**2, axis=axis, keepdims=True))

        # edit mask to find the bad values
        new_mask[np.where(np.abs(data - med)>= rej_req[i] * st_dev)] = False

        # re-assign clipped to new values
        clipped = np.where(new_mask, data, np.nan)

    # return the boolean mask
    return new_mask

def disk(r, center, im_shape):
    """This function takes in information on the size of the 
    overall image, the location (center) for a circle, and the 
    radius of said circle to create a 2D mask array of a disk.

    Parameters
    ----------
    r : int or float
        this is the radius of the disk

    center: 2D array or tuple 
        the center of the disk (y,x)

    im_shape: 2D array or tuple
        the size of the total image (y,x)
        
    Returns
    -------
    im_disk: 2D Boolean array
        2D mask with the image of a disk, the pixels within the 
        disk are True, the pixels outside the disk are False.

    Examples
    --------
    >>>
    
    Revisions
    ---------
    2026-10-22 ro235529@ucf.edu created the file and function
    """
    # create array to hold all the x and y coordinates
    coord = np.indices(im_shape)
    
    # distance of each point from the center
    dist = np.sqrt((coord[0]-center[0])**2 + (coord[1]-center[1])**2)

    # create the boolean, true for pixels less than radius
    im_disk = dist <= r

    return im_disk

def apphot(obj, bad_mask, aper_r, inner_r, outer_r, center):
    """This function takes in an image and performs aperature 
    photometry, returning the stellar flux, average sky value, and 
    number of bad pixels as a tuple.

    Within this function, a mask will be created for the sky annulus 
    and the aperture of the star using the disk() function. 
    
    Parameters
    ----------
    obj: 2d array
        this is the image data in the form of a 2D array

    bad_mask: 2D Boolean 
        2D boolean array that has False for any bad pixels to be 
        excluded from the calculations
        
    aper_r : int or float
        this is the radius aperture disk

    inner_r : int or float
        this is the radius of the inner annulus

    outer_r : int or float
        this is the radius of the outer annulus

    center: 2D array or tuple 
        the center of the disk (y,x)
        
    Returns
    -------
    flux : float
        the calculates stellar flux

    avg_sky : float
        the calculated average sky value

    nbad_pix : int
        the number of bad pixels in the image

    See Also
    --------
    disk : this function is used to create the circular masks
        for the annulus and the aperture

    Examples
    --------
    >>>
    
    Revisions
    ---------
    2026-11-6 ro235529@ucf.edu created the file and function
    2026-11-27 ro235529@ucf.edu edited the file for project
                removed the mask application to the aperture
                removed the trimming of the image
    """
    # copy the image so it does not change, and apply bad_pix mask
    data = obj.copy()
    if bad_mask is not None:
        mask = bad_mask.copy()
    else:
        mask = np.full(data.shape, True)

    # create disks for aperature and annulus masks 
    aper    =  disk(aper_r,  center, data.shape) 
    annulus = (disk(outer_r, center, data.shape) \
             ^ disk(inner_r, center, data.shape)) & mask

    # calculate average sky from annulus mask
    nsky    = np.sum(annulus)
    sky     = np.sum(data[annulus])
    avg_sky = sky / nsky

    # subtract this value from each pixel in the sub-image
    data[mask] -= avg_sky
    
    # calc stellar flux from aper mask
    flux = np.sum(data[aper])

    # number of bad pixels
    nbad_pix = np.sum(mask[aper] == False)
    
    # return the values
    return flux, avg_sky, nbad_pix