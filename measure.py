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

def transfer_client():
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

        client.SetStreamMode(ViconDataStream.Client.StreamMode.EClientPull)

        for sampleName, sampleValue in client.GetLatencySamples().items():
            print(sampleName, sampleValue)

        for frameRateName, frameRateValue in client.GetFrameRates().items():
            print(frameRateName, frameRateValue)

        client.SetAxisMapping(ViconDataStream.Client.AxisMapping.EForward, ViconDataStream.Client.AxisMapping.ELeft,
                              ViconDataStream.Client.AxisMapping.EUp)
        xAxis, yAxis, zAxis = client.GetAxisMapping()

        try:
            client.SetTimingLog('', '')
        except ViconDataStream.DataStreamException as e:
            print('Failed to set timing log')

        while True:

            cmd = input("measure this point?")
            if cmd == 'yes':
                client.GetFrame()
                position = client.GetMarkerGlobalTranslation("Measurement", "key")
                print("Pos: ", position[0][0]*0.05, position[0][1]*0.05)
            time.sleep(0.12)

    except ViconDataStream.DataStreamException as e:
        print('Handled data stream error', e)


# def vicon_thread():
#     t = threading.Thread(target=transfer_client, daemon=True)
#     t.start()



if __name__ == "__main__":
    transfer_client()
