import os, io, datetime, requests, time, connection
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from PIL import Image
import pillow_heif

def main():
    total_count = 0
    control_id = -1
    # plot_start can later be date dependant
    # to create brackets like 1-7, 8-14, 15-21
    service = get_drive_service()
    folders = get_drive_folders(service)
    dates = connection.get_control_dates()

    print("Dates list: ")
    print(dates)

    for folder in folders:
        plot_start = 1
        iso_date = datetime.datetime.strptime(folder.get("name"), "%m-%d-%y").date().isoformat()
        if iso_date not in dates and dates is not None:
            pictures = get_drive_pictures(service, folder.get("id"))
            for picture in pictures:
                try:
                    print("Attempting to send picture "+picture.get("name"))
                    status = send_drive_picture(service, picture, control_id, plot_id=plot_start)
                    print("Success.")
                    total_count += 1
                except Exception as e:
                    print("Failed.")
                    print(e)
                    continue
                finally:
                    plot_start += 1
        if iso_date in dates and dates is not None:
            pictures = get_drive_pictures(service, folder.get("id"))
            c_pictures = connection.get_control_pictures(date=iso_date)
            for picture in pictures:
                drive_name = picture.get("name")
                base_name, _ = os.path.splitext(drive_name)
                if base_name not in c_pictures:
                    try:
                        print("Attempting to send picture "+picture.get("name"))
                        status = send_drive_picture(service, picture, control_id, plot_id=plot_start)
                        print("Success.")
                        total_count += 1
                    except Exception as e:
                        print("Failed.")
                        print(e)
                        continue
                    finally:
                        plot_start += 1
                else:
                    plot_start += 1
                    
    print("Total count of drive images sent to database:", total_count)


def get_drive_service():

    SCOPES = ["https://www.googleapis.com/auth/drive"]
    creds = None

    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "credentials.json", SCOPES
            )
            creds = flow.run_local_server(port=0)
        # Save the credentials for the next run
        with open("token.json", "w") as token:
            token.write(creds.to_json())

    service = build("drive", "v3", credentials=creds)

    return service

def get_drive_folders(service):

    target_folder = "1O13heowcnXLDJFpIvr1VR7YYAm9WbNmr"
    query = (
        f"'{target_folder}' in parents and "
        "mimeType = 'application/vnd.google-apps.folder' and "
        "trashed = false"
    )

    folders = []
    page_token = None

    while True:
        response = (
            service.files().list(
                q=query,
                spaces="drive",
                fields="nextPageToken, files(id, name)",
                pageToken=page_token,
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
            )
            .execute()
        )

        folders.extend(response.get("files", []))
        page_token = response.get("nextPageToken")
        if not page_token:
            break

    return folders

def get_drive_pictures(service, target_folder):

    query = (
        f"'{target_folder}' in parents and "
        "mimeType contains 'image/' and "
        "trashed = false"
    )

    pictures = []
    page_token = None

    while True:
        response = (
            service.files().list(
                q=query,
                orderBy="name asc",
                spaces="drive",
                fields="nextPageToken, files(id, name)",
                pageToken=page_token,
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
            )
            .execute()
        )

        pictures.extend(response.get("files", []))
        page_token = response.get("nextPageToken")
        if not page_token:
            break

    return pictures

def heic_buffer_to_jpeg_buffer(heic_buffer: io.BytesIO, quality: int = 90) -> io.BytesIO:
    heic_buffer.seek(0)
    with Image.open(heic_buffer) as img:
        exif_bytes = img.info.get("exif")
        rgb_img = img.convert("RGB")

        jpeg_buffer = io.BytesIO()
        save_kwargs = {"format": "JPEG", "quality": quality}
        if exif_bytes:
            save_kwargs["exif"] = exif_bytes

        rgb_img.save(jpeg_buffer, **save_kwargs)

    jpeg_buffer.seek(0)
    return jpeg_buffer

def send_drive_picture(service, picture, control_id, plot_id):
    endpoint_url = "http://100.76.229.28:8000/save_image/"
    # camera_id determines which control the picture is saved under
    # Can also make date dependant for 1-3 rep controls
    camera_id = control_id
    mime_type="image/jpeg"
    request = service.files().get_media(fileId=picture["id"], supportsAllDrives=True)
    raw_buffer = io.BytesIO()
    downloader = MediaIoBaseDownload(raw_buffer, request)

    done = False
    while not done:
        _, done = downloader.next_chunk()

    raw_buffer.seek(0)

    drive_name = picture.get("name")
    upload_buffer = heic_buffer_to_jpeg_buffer(raw_buffer)
    base_name, _ = os.path.splitext(drive_name)
    upload_name = f"{base_name}.jpg"

    files = {
        "image": (upload_name, upload_buffer, mime_type)
    }
    body_data = {
        "cameraID": str(camera_id),
        "plotID": str(plot_id)
    }

    response = requests.post(endpoint_url, data=body_data, files=files)
    response.raise_for_status()
    return response.json()

if __name__ == "__main__":
    pillow_heif.register_heif_opener()
    main()