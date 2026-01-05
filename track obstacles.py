from __future__ import print_function
import argparse
from vicon_dssdk import ViconDataStream
import os
import time
import math
import numpy as np
import tempfile
import multiprocessing as mp
import socket
import json
import time
import datetime
import sys

UDP_IP = "10.87.67.199"
UDP_PORT = 5005
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
print(sock)

global subjectNames
global segments
global coordinates_buffer
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('host', nargs='?', help="Host name, in the format of server:port", default="localhost:801")
args = parser.parse_args()

client = ViconDataStream.Client()

def tuple_average(t1, t2, t3):
    x = (t1[0]+t2[0]+t3[0])/3*0.05
    y = (t1[1]+t2[1]+t3[1])/3*0.05
    z = (t1[2]+t2[2]+t3[2])/3*0.05
    return [x, y, z]

try:
    client.Connect(args.host)
    # Check the version
    print('Version', client.GetVersion())

    # Check setting the buffer size works
    client.SetBufferSize(1)

    # Enable all the data types
    client.EnableSegmentData()
    client.EnableMarkerData()

    # Report whether the data types have been enabled
    print('Segments', client.IsSegmentDataEnabled())

    HasFrame = False
    timeout = 50
    while not HasFrame:
        print('.')
        try:
            if client.GetFrame():
                HasFrame = True
            timeout = timeout - 1
            if timeout < 0:
                print('Failed to get frame')
                sys.exit()
        except ViconDataStream.DataStreamException as e:
            client.GetFrame()

    # Try setting the different stream modes
    client.SetStreamMode(ViconDataStream.Client.StreamMode.EClientPull)
    # print('Get Frame Pull', client.GetFrame(), client.GetFrameNumber())
    #
    # print('Frame Rate', client.GetFrameRate())
    #
    # print('Total Latency', client.GetLatencyTotal())
    # print('Latency Samples')
    for sampleName, sampleValue in client.GetLatencySamples().items():
        print(sampleName, sampleValue)

    #print('Frame Rates')
    for frameRateName, frameRateValue in client.GetFrameRates().items():
        print(frameRateName, frameRateValue)

    client.SetAxisMapping(ViconDataStream.Client.AxisMapping.EForward, ViconDataStream.Client.AxisMapping.ELeft,
                          ViconDataStream.Client.AxisMapping.EUp)
    xAxis, yAxis, zAxis = client.GetAxisMapping()
    #print('X Axis', xAxis, 'Y Axis', yAxis, 'Z Axis', zAxis)

    #print('Server Orientation', client.GetServerOrientation())

    try:
        client.SetTimingLog('', '')
    except ViconDataStream.DataStreamException as e:
        print('Failed to set timing log')
    objectNames = set()
    subjectNames = client.GetSubjectNames()  # Get the names of all the subjects
    for subjectName in subjectNames:
        type = subjectName.split('-')[0]
        if type == "building":
            objectNames.add(subjectName)
    print(objectNames)
    startTime = time.time()
    while True:
        client.GetFrame()
        frameNumber = client.GetFrameNumber()
        frameRate = client.GetFrameRate()
        currentTime = round(frameNumber / frameRate, 2)

        #for subjectName in subjectNames:
        for objectName in objectNames:
            marker0, marker0_occ = client.GetMarkerGlobalTranslation(objectName, "marker0")
            marker1, marker1_occ = client.GetMarkerGlobalTranslation(objectName, "marker1")
            marker2, marker2_occ = client.GetMarkerGlobalTranslation(objectName, "marker2")
            marker3, marker3_occ = client.GetMarkerGlobalTranslation(objectName, "marker3")
            marker4, marker4_occ = client.GetMarkerGlobalTranslation(objectName, "marker4")
            marker5, marker5_occ = client.GetMarkerGlobalTranslation(objectName, "marker5")
            marker6, marker6_occ = client.GetMarkerGlobalTranslation(objectName, "marker6")

            if marker0_occ:
                if marker1_occ or marker2_occ or marker3_occ:
                    translation = [-1]
                else:
                    translation = tuple_average(marker1, marker2, marker3)
            else:
                translation = [marker0[0]*0.05,marker0[1]*0.05,marker0[2]*0.05]
            rotation = [list(marker1), list(marker2), list(marker3), list(marker4), list(marker5), list(marker6)]
            occlusion = [marker1_occ, marker2_occ, marker3_occ, marker4_occ, marker5_occ,marker6_occ]

            packet = {
                #"timestamp": round(time.time()-startTime,2),
                "subject": objectName,
                "timestamp": currentTime,
                "position": translation,
                "orientation": rotation,
                "occlusion": occlusion
            }
            sock.sendto(json.dumps(packet).encode('utf-8'), (UDP_IP, UDP_PORT))
            print(packet)

            time.sleep(0.06)

except ViconDataStream.DataStreamException as e:
    # timer = 0
    # while True:
    #     objectName = "building-1"
    #     #for subjectName in subjectNames:
    #     marker1 = (0,1,4)
    #     marker2 = (0,0,4)
    #     marker3 = (1,0.2,4)
    #
    #     translation = tuple_average(marker1, marker2, marker3)
    #     rotation = [list(marker1), list(marker2), list(marker3)]
    #
    #     packet = {
    #         "timestamp": timer,
    #         "subject": objectName,
    #         "position": translation,
    #         "orientation": rotation
    #     }
    #     sock.sendto(json.dumps(packet).encode('utf-8'), (UDP_IP, UDP_PORT))
    #     time.sleep(2)
    #     timer += 2
    #     marker1 = (-4, 1, 0)
    #     marker2 = (-4, 0, 0)
    #     marker3 = (-4, 0.2, 1)
    #
    #     translation = tuple_average(marker1, marker2, marker3)
    #     rotation = [list(marker1), list(marker2), list(marker3)]
    #
    #     packet = {
    #         "timestamp": timer,
    #         "subject": objectName,
    #         "position": translation,
    #         "orientation": rotation
    #     }
    #     sock.sendto(json.dumps(packet).encode('utf-8'), (UDP_IP, UDP_PORT))
    #
    #     time.sleep(2)
    #     timer += 2
    print('Handled data stream error', e)


