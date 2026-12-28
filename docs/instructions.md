# Ingesting the data from 
 - Download the data from 'data\raw\source\data.txt'
 - Create and EC2 instance > docker container > mcr.microsoft.com/mssql/server:2022-latest
 - Spin up the Legacy MSSQL Server


 docker run -e "ACCEPT_EULA=Y" -e "MSSQL_SA_PASSWORD=FdeEnterprisePass123!" -p 1433:1433 --name legacy-mssql -d mcr.microsoft.com/mssql/server:2022-latest

# or multi-line in windows 
docker run -e "ACCEPT_EULA=Y" -e "MSSQL_SA_PASSWORD=FdeEnterprisePass123!" ^
   -p 1433:1433 --name legacy-mssql ^
   -d mcr.microsoft.com/mssql/server:2022-latest

# or multi-line unix
docker run -e "ACCEPT_EULA=Y" -e "MSSQL_SA_PASSWORD=FdeEnterprisePass123!" \
   -p 1433:1433 --name legacy-mssql \
   -d mcr.microsoft.com/mssql/server:2022-latest

# or multi-line with volume inside EC2
docker run -v mssql_data:/var/opt/mssql \
  -e "ACCEPT_EULA=Y" \
  -e "MSSQL_SA_PASSWORD=FdeEnterprisePass123!" \
  -p 1433:1433 \
  --name legacy-mssql \
  -d mcr.microsoft.com/mssql/server:2022-latest



 - install the req > pip install -r requirements.txt

 - python scripts\ingest_legacy_data.py


 # Connecting to the data
  - The recommendation is to use VS code extension : "SQL Server (mssql)" by microsoft


 - Click on icon that looks like server or refrigarator, not the one with cylinder
 - Add connection
 - Fill the below :
 ```
Profile Name: legacy-mssql
Server name*: localhost
Port: 1433
Trust server certificate: 🟩 Check this box / turn it ON (Crucial for Docker)
Authentication type*: SQL Login
User name*: sa
Password*: FdeEnterprisePass123!
Save Password: 🟩 Check this box
Database name: Type master (or leave it on "Select a database")
Encrypt: ⚠️ Change this from Mandatory to Optional (or False)
```


# instruction for Ec2 instance > database

 - Instance type : c7i-flex.large
 - storage : 30 gb
 - ubuntu (linux)
 - Security group > attach the security while creating ec2 instance
 - Launch instance
 - SSH using .pem file from your system
 - install the docker

 ``` 
 docker run -v mssql_data:/var/opt/mssql \
  -e "ACCEPT_EULA=Y" \
  -e "MSSQL_SA_PASSWORD=FdeEnterprisePass123!" \
  -p 1433:1433 \
  --name legacy-mssql \
  -d mcr.microsoft.com/mssql/server:2022-latest
  ``` 

 - copy the ip address of the ec2 (public)