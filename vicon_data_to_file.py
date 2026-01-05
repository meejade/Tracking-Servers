from __future__ import print_function
import csv
from datetime import datetime
from datetime import time
import time
from vicon_dssdk import ViconDataStream
import argparse
import sys

def transfer_client(file_name):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('host', nargs='?', help="Host name, in the format of server:port", default="localhost:801")
    args = parser.parse_args()
    with open(file_name+'.csv','w') as csvfile:
        csv_writer = csv.writer(csvfile)
        csv_writer.writerow(["Time", "Name", "X", "Y", "Z"])
    client = ViconDataStream.Client()

    try:
        client.Connect(args.host)
        # Check the version
        print('Version', client.GetVersion())

        # Check setting the buffer size works
        client.SetBufferSize(1)

        # Enable all the data types
        #client.EnableSegmentData()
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

        objectNames = []
        subjectNames = client.GetSubjectNames()  # Get the names of all the subjects
        for subjectName in subjectNames:
            objectNames.append(subjectName.split('-')[0])
        print(objectNames)

        markers = client.GetMarkerNames("group")
        print('Markers', markers)
        while True:
            client.GetFrame()
            frameNumber = client.GetFrameNumber()
            frameRate = client.GetFrameRate()
            currentTime = datetime.now()

            coord, x = client.GetMarkerGlobalTranslation("group","chest")
            print('coord', coord)
            with open(file_name + '.csv', 'a') as csvfile:
                csv_writer = csv.writer(csvfile)
                csv_writer.writerow([currentTime, 'chest', coord[0], coord[1], coord[2]])

            time.sleep(0.12)

    except ViconDataStream.DataStreamException as e:
        print('Handled data stream error', e)

if __name__ == '__main__':
    file_name = "vicon data"
    transfer_client(file_name)