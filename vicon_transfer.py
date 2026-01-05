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
coordinates_buffer = []
subjectNames = []
segments = {}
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
    def __init__(self, timestamp, subject, segment, position, orientation):
        self.timestamp = timestamp
        self.subject = subject
        self.segment = segment
        self.position = position
        self.orientation = orientation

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
        translation = (0, 0, 0)
        rotation = (0,90,0)
        v_data = ViconData(timer, "Cockroach-96", "Cockroach-96", translation, rotation)
        coordinates_buffer.append(v_data)
        v_data = ViconData(timer, "Cockroach-c8", "Cockroach-c8", translation, rotation)
        coordinates_buffer.append(v_data)
        print(f"append 1 at {time.time()}")
        time.sleep(5)
        timer += 5
        translation = (1, 0, 0)
        rotation = (0, 0, 0)
        v_data = ViconData(timer, "Cockroach-96", "Cockroach-96", translation, rotation)
        coordinates_buffer.append(v_data)
        translation = (-1, 0, 0)
        v_data = ViconData(timer, "Cockroach-c8", "Cockroach-c8", translation, rotation)
        coordinates_buffer.append(v_data)
        print(f"append 2 at {time.time()}")
        time.sleep(5)
        timer += 5
        translation = (1, 0, 1)
        rotation = (0, -90, 0)
        v_data = ViconData(timer, "Cockroach-96", "Cockroach-96", translation, rotation)
        coordinates_buffer.append(v_data)
        translation = (-1, 0, -1)
        v_data = ViconData(timer, "Cockroach-c8", "Cockroach-c8", translation, rotation)
        coordinates_buffer.append(v_data)
        print(f"append 3 at {time.time()}")
        time.sleep(5)
        timer += 5
        translation = (0, 0, 1)
        rotation = (0, 0, 0)
        v_data = ViconData(timer, "Cockroach-96", "Cockroach-96", translation, rotation)
        coordinates_buffer.append(v_data)
        translation = (0, 0, -1)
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
                init_cmd = {"type":"initialized","data":segments}
                await websocket.send(json.dumps(init_cmd))
                # if not thread_started:
                #     t.start()
                #     thread_started = True
                is_init = True
                coordinates_buffer.clear()
            elif json_data["request"] == "tracing":
                # for subject in subjectNames:
                #     for segment in segments[subject]:
                if coordinates_buffer:
                    cmd = coordinates_buffer[0]
                    trace_cmd = {"type": "tracing", "data": cmd.__dict__}
                    await websocket.send(json.dumps(trace_cmd))
                    print(f"{datetime.datetime.now().time()} - Send:{cmd.__dict__} at {time.time()}")
                    if coordinates_buffer:
                        coordinates_buffer.pop(coordinates_buffer.index(cmd))
                else:
                    print(f"wait at {time.time()}")
        except Exception as e :
            print("Handler Exception : ", e)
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



def transfer_client():
    global subjectNames
    global segments
    global coordinates_buffer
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

        subjectNames = client.GetSubjectNames()  # Get the names of all the subjects
        
        while True:
            client.GetFrame()
            frameNumber = client.GetFrameNumber()
            frameRate = client.GetFrameRate()
            currentTime = round(frameNumber / frameRate, 2)

            for subjectName in subjectNames:
                p_head, occlu_head = client.GetMarkerGlobalTranslation(subjectName, "head")
                p_body, occlu_body = client.GetMarkerGlobalTranslation(subjectName, "body")
                p_tail, occulu_tail = client.GetMarkerGlobalTranslation(subjectName, "tail")
                p_ref, occlu_ref = client.GetMarkerGlobalTranslation(subjectName, "ref")
                # print("Head: ", p_head)
                # print("Body: ", p_body)
                # print("Tail: ", p_tail)
                # print("Ref: ", p_ref)
                # p_head = np.array(p_head)
                # p_body = np.array(p_body)
                # p_tail = np.array(p_tail)
                # p_ref = np.array(p_ref)
                # vertical_vector = p_head - p_tail
                # yaw = math.atan2(vertical_vector[0], vertical_vector[1])
                # pitch = math.atan2(vertical_vector[2], math.sqrt(vertical_vector[0] ** 2 + vertical_vector[1] ** 2))
                # horizontal_vector = p_head - p_ref
                # # print("horizontal_vector: ", horizontal_vector)
                # cross = np.cross(vertical_vector, horizontal_vector)
                # ref_vector = cross / np.linalg.norm(vertical_vector)
                # print("ref_vector: ", ref_vector)
                # # print("distance: ", distance)
                # roll = math.atan2(ref_vector[2], math.sqrt(ref_vector[0] ** 2 + ref_vector[1] ** 2))
                # yaw_degree = math.degrees(yaw)
                # pitch_degree = math.degrees(pitch)
                # roll_degree = math.degrees(roll)+90
                # if roll_degree >= 180:
                #     roll_degree -= 360
                # if ref_vector[0]>0:
                #     roll_degree = -roll_degree
                # print("yaw, pitch, roll: ", yaw_degree, pitch_degree, roll_degree)
            #     #print(subjectName)
                segmentNames = client.GetSegmentNames(subjectName)  # For each subject,get the names of all the rigid bodies(trackers)
                segments[subjectName] = segmentNames
            #     # translation,occlu_trans = client.GetMarkerGlobalTranslation(subjectName, "Tail")
            #     # print("position of Tail : ", translation)
            #     for segmentName in segmentNames:
            #         translation, occlu_trans = client.GetSegmentGlobalTranslation(subjectName, segmentName)
            #         rotation, occlu_rot = client.GetSegmentGlobalRotationQuaternion(subjectName, segmentName)
                    #rotation_E, occlu_rot_E = client.GetSegmentGlobalRotationEulerXYZ(subjectName, segmentName)
                    # euler_rotation = (math.degrees(rotation_E[0]), math.degrees(rotation_E[1]), math.degrees(rotation_E[2]))
                    # print("rotation_E", euler_rotation)
            #     translation = p_body-[0,10,0]
            #     translation = tuple(translation.tolist())
                # rotation = R.from_euler('xyz',[pitch,yaw,roll]).as_quat()
                # rotation = tuple(rotation.tolist())
                #rotation = (pitch_degree,yaw_degree,roll_degree)
                # print('Translation', translation)
                # print('Rotation', rotation)
                translation = p_body
                rotation = (p_head,p_tail,p_ref)
                #print(rotation)
                if is_init:
                    v_data = ViconData(currentTime, subjectName, subjectName, translation, rotation)
                    coordinates_buffer.append(v_data)
            time.sleep(0.12)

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
        if iface == "Wi-Fi 2":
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
