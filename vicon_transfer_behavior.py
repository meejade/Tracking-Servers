from __future__ import print_function

import datetime
import math

import numpy as np
import pandas as pd
import csv
import random
from datetime import time
import time
import psutil
import asyncio
import json
import websockets as websockets
from vicon_dssdk import ViconDataStream
import threading
import argparse
import sys
from scipy.spatial.transform import Rotation as R

address = ""
t = threading.Thread()
target = {}
subjectNames = []
objectNames = set()
timer = 0.0
thread_started = False
is_init = False
# subjectNames.append("Cockroach-96")
# seg_list = ["Cockroach-96"]
# segments["Cockroach-96"] = seg_list
# subjectNames.append("Cockroach-c8")
# seg_list = ["Cockroach-c8"]
# segments["Cockroach-c8"] = seg_list
# subjectNames.append("Cockroach-1")
# seg_list = ["Cockroach-1"]
# segments["Cockroach-1"] = seg_list
class ViconData:
    def __init__(self, timestamp, subject, position, orientation, occlusion):
        self.timestamp = timestamp
        self.subject = subject
        self.position = position
        self.orientation = orientation
        self.occlusion = occlusion

def preset_file_reading():
    global timer
    print("Preset Reading")
    df = pd.read_csv("trace-fixed.csv")
    for index,row in df.iterrows():
        current_timer = row["TimeStamp"]
        position = (row["X"], (row["Y"]), row["Z"])
        orientation = (row["Pitch"], row["Yaw"], float(row["Roll"]))
        #orientation = (0,0,0)
        v_data = ViconData(current_timer, "Cockroach-1", "Cockroach-1", position, orientation)
        #time.sleep(current_timer-timer)
        coordinates_buffer.append(v_data)
        #print(time.time(),"---",current_timer,position,orientation)
        timer = current_timer
    while True:
        time.sleep(1)

def test_sending():
    global timer
    while True:
        timer += 5
        translation = (0, 0, 80)
        rotation = ((32,-16,7),(33,-46,7),(28,-20,7))
        v_data = ViconData(timer, "Cockroach-96", "Cockroach-96", translation, rotation)
        coordinates_buffer.append(v_data)
        v_data = ViconData(timer, "Cockroach-c8", "Cockroach-c8", translation, rotation)
        coordinates_buffer.append(v_data)
        print(f"append 1 at {time.time()}")
        time.sleep(5)
        timer += 5
        translation = (200, 0, 80)
        rotation = ((19,-27,7),(48,-21,7),(25,-38,7))
        v_data = ViconData(timer, "Cockroach-96", "Cockroach-96", translation, rotation)
        coordinates_buffer.append(v_data)
        translation = (-200, 0, 80)
        v_data = ViconData(timer, "Cockroach-c8", "Cockroach-c8", translation, rotation)
        coordinates_buffer.append(v_data)
        print(f"append 2 at {time.time()}")
        time.sleep(5)
        timer += 5
        translation = (200, 200, 80)
        rotation = ((28,-36,6),(25,-6,7),(36,-31,7))
        v_data = ViconData(timer, "Cockroach-96", "Cockroach-96", translation, rotation)
        coordinates_buffer.append(v_data)
        translation = (-200, -200, 80)
        v_data = ViconData(timer, "Cockroach-c8", "Cockroach-c8", translation, rotation)
        coordinates_buffer.append(v_data)
        print(f"append 3 at {time.time()}")
        time.sleep(5)
        timer += 5
        translation = (0, 200, 80)
        rotation = ((77,-11,7),(47,-15,7),(71,0,7))
        v_data = ViconData(timer, "Cockroach-96", "Cockroach-96", translation, rotation)
        coordinates_buffer.append(v_data)
        translation = (0, -200, 80)
        v_data = ViconData(timer, "Cockroach-c8", "Cockroach-c8", translation, rotation)
        coordinates_buffer.append(v_data)
        print(f"append 4 at {time.time()}")
        time.sleep(5)
    # while True:
    #     timer += 1
    #     translation = (random.uniform(-5.0,5.0),0,random.uniform(-5.0,5.0))
    #     rotation = (random.uniform(-180.0,180.0),random.uniform(-180.0,180.0),random.uniform(-180.0,180.0))
    #     v_data = ViconData(timer, "Cockroach-1", "Cockroach-1", translation, rotation)
    #     coordinates_buffer.append(v_data)
    #     # translation = (random.uniform(-5.0,5.0),0,random.uniform(-5.0,5.0))
    #     # rotation = (random.uniform(-180.0,180.0),random.uniform(-180.0,180.0),random.uniform(-180.0,180.0))
    #     # v_data = ViconData(timer, "Cockroach-2", "Cockroach-2", translation, rotation)
    #     # coordinates_buffer.append(v_data)
    #     time.sleep(1)


async def handler(websocket):
    global t
    global thread_started
    global is_init
    global objectNames
    while True:
        try:
            message = await websocket.recv()
            print(f"{datetime.datetime.now().time()} - receive message  : {message}")
            json_data = json.loads(message)
            print(json_data)
            if json_data["request"] == "connect":
                connect_cmd = {"type": "ViconConnected"}
                await websocket.send(json.dumps(connect_cmd))
                print("send connected")
            elif json_data["request"] == "init":
                names = list(objectNames)
                init_cmd = {"type":"initialized","data":names}
                await websocket.send(json.dumps(init_cmd))
                # if not thread_started:
                #     t.start()
                #     thread_started = True
                is_init = True
            elif json_data["request"] == "tracing":
                # for subject in subjectNames:
                #     for segment in segments[subject]:
                for objectName in objectNames:
                    if target[objectName] != -1:
                        cmd = target[objectName]
                        trace_cmd = {"type": "tracing", "data": cmd.__dict__}
                        await websocket.send(json.dumps(trace_cmd))
                        print(f"{datetime.datetime.now().time()} - Send:{cmd.__dict__} at {time.time()}")
                        target[objectName] = -1
                    else:
                        print(f"wait at {time.time()}")
        except Exception as e :
            print("aaa Handler Exception : ", e)
            is_init = False
            break

async def tracing_server():
    global address
    print(address)
    try:
        async with websockets.serve(handler, address, 8080, ping_timeout=5):
            print("start server at 8080")
            await asyncio.Future()
    except Exception as e :
        print(e)

def all_visible(occu):
    for occ in occu:
        if occ is True:
            return False
    return True

def transfer_client():
    global subjectNames
    global segments
    global coordinates_buffer
    global objectNames
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('host', nargs='?', help="Host name, in the format of server:port", default="localhost:801")
    args = parser.parse_args()

    client = ViconDataStream.Client()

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
        # print('Segments', client.IsSegmentDataEnabled())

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

        subjectNames = client.GetSubjectNames()  # Get the names of all the subjects
        for subjectName in subjectNames:
            type = subjectName.split('-')[0]
            if type != "building":
                name = subjectName.split('.')[0]
                objectNames.add(name)
                target[name] = -1
        print(objectNames)
        print(list(objectNames))
        while True:
            client.GetFrame()
            frameNumber = client.GetFrameNumber()
            frameRate = client.GetFrameRate()
            currentTime = round(frameNumber / frameRate, 2)
            #for subjectName in subjectNames:
            for objectName in objectNames:
                p_head, occlu_head = client.GetMarkerGlobalTranslation(objectName+".upper", "head")
                p_chest, occlu_chest = client.GetMarkerGlobalTranslation(objectName+".upper", "chest")
                p_chest_left, occulu_chest_left = client.GetMarkerGlobalTranslation(objectName+".upper", "chest_left")

                p_tail, occlu_tail = client.GetMarkerGlobalTranslation(objectName+".lower", "tail")
                p_abdomen, occlu_abdomen = client.GetMarkerGlobalTranslation(objectName+".lower", "abdomen")
                p_chest_right, occulu_chest_right, = client.GetMarkerGlobalTranslation(objectName+".lower", "chest_right")

                # segmentNames = client.GetSegmentNames(subjectName)  # For each subject,get the names of all the rigid bodies(trackers)
                # segments[subjectName] = segmentNames
                translation = (p_chest[0]*0.05, p_chest[1]*0.05, p_chest[2]*0.05)
                rotation = (p_head,p_chest,p_chest_left,p_tail,p_abdomen,p_chest_right)
                occlusion = (occlu_head,occlu_chest,occulu_chest_left,occlu_tail,occlu_abdomen,occulu_chest_right)
                #print(objectName,":",datetime.datetime.now().time(),"---",rotation)
                #print("is init? ",is_init)
                if is_init:
                    #print("Get In")
                    #if frameNumber % 10 == 0:
                    v_data = ViconData(currentTime, objectName, translation, rotation, occlusion)
                    target[objectName] = v_data
                    #print(translation)
                else:
                    if all_visible(occlusion):
                        if abs(p_head[0]-p_chest[0]) <= 1 and (p_head[1]-p_chest[1]) > 5:
                            print("head: ", p_head)
                            print("chest: ",p_chest)
                            print("chest_left: ",p_chest_left)
                        if abs(p_abdomen[0]-p_tail[0]) <= 1 and (p_abdomen[1]-p_tail[1]) > 5:
                            print("chest_right: ", p_chest_right)
                            print("abdomen: ",p_abdomen)
                            print("tail: ",p_tail)
                    # print("head: ",p_head)
                    # print("chest: ",p_chest)
                    # print("chest_left: ",p_chest_left)
                    # print("chest_right: ",p_chest_right)
                    # print("abdomen: ",p_abdomen)
                    # print("tail: ",p_tail)
            time.sleep(0.1)

    except ViconDataStream.DataStreamException as e:
        print('Handled data stream error', e)


# def vicon_thread():
#     t = threading.Thread(target=transfer_client, daemon=True)
#     t.start()

def main():
    global address
    global t
    addresses = psutil.net_if_addrs()
    for iface, addr_list in addresses.items():
        # print(iface)
        if iface == "Wi-Fi 3":
            for addr in addr_list:
                #                print(addr.family.name)
                #                print(addr.address)
                if addr.family.name == 'AF_INET':
                    print(f"  IPv4: {addr.address}")
                    address = addr.address
    t = threading.Thread(target=transfer_client)
    #t = threading.Thread(target=test_sending)
    #t = threading.Thread(target=preset_file_reading)
    t.start()
    asyncio.run(tracing_server())


if __name__ == "__main__":
    print("Hello")
    main()
