# Example failing programs (baseline, first occurrence per model x category)

## runs, but violates task spec

### Qwen2.5-Coder 1.5B — LunchTime (paraphrase 4, sample 4)

> Ask Jill in her office if she want to go for lunch tomorrow. If yes, give her some reasonable time options and ask her to choose a time. Finally come back and tell me what she said.

```python
def task_program(): 
    go_to("Jill's office")
    response = ask("Jill", "Do you want to go for lunch tomorrow?", ["Yes", "No"])
    if response == "Yes":
        time_options = ["10:00 AM", "2:00 PM", "4:00 PM"]
        response = ask("", "Please choose a time for lunch", time_options)
        go_to("Jill's office")
        say("You have chosen to go for lunch at " + response)
    else:
        go_to("Jill's office")
        say("I will not go for lunch tomorrow")
```
errors: `[]`  
failed checks: `['ask_time', 'not_ask_time', 'say_constraint']`

### Llama-3.2 3B — MovieMessenger (paraphrase 3, sample 3)

> Go to Sally's office and ask her if she wants to go to the cinema with Mark. Tell Mark what Sally said, and if yes, ask Mark whether he wants to leave at 4PM, 5PM, or 6PM, and then go back to Sally's office and tell her what Mark said.

```python
def task_program():    
    start_loc = get_current_location()
    go_to("Sally's office")
    response = ask("Sally", "Do you want to go to the cinema with Mark?", ["Yes", "No"])
    if response == "Yes":
        go_to("Mark's office")
        mark_response = ask("Mark", "What time do you want to leave for the cinema?", ["4PM", "5PM", "6PM"])
        go_to("Sally's office")
        say("Sally said: " + response)
        if mark_response == "4PM":
            say("Mark said: 4PM")
        elif mark_response == "5PM":
            say("Mark said: 5PM")
        else:
            say("Mark said: 6PM")
```
errors: `[]`  
failed checks: `['go_to_check', 'sally_decision', 'say_before_ask']`

### Mistral 7B Instruct v0.3 — LunchTime (paraphrase 0, sample 2)

> Go to Jill's office and ask her if she'd like to go for lunch tomorrow. If yes, ask her at what time (offer her some reasonable options). Come back and tell me what she said.

```python
def task_program():
    go_to("Jill's office")
    response = ask("Jill", "Would you like to go for lunch tomorrow?", ["Yes", "No"])
    if response == "Yes":
        options = ["12:00 PM", "1:00 PM", "2:00 PM"]
        time = ask("Jill", "What time would you like to go for lunch?", options)
        say("Jill wants to go for lunch at " + time)
    else:
        say("Jill does not want to go for lunch tomorrow")
```
errors: `[]`  
failed checks: `['say_constraint']`

### Qwen2.5-Coder 7B — LunchBreak (paraphrase 0, sample 0)

> Ask if Alice and Bob in their offices are up for lunch. If yes, tell them that we'll meet in the lobby in 5 minutes. Come back and tell me who all are joining for lunch.

```python
def task_program(): 
    start_loc = get_current_location()
    go_to("Alice's office")
    response_alice = ask("Alice", "Are you up for lunch?", ["Yes", "No"])
    go_to("Bob's office")
    response_bob = ask("Bob", "Are you up for lunch?", ["Yes", "No"])
    go_to(start_loc)
    if response_alice == "Yes" and response_bob == "Yes":
        say("We will meet in the lobby in 5 minutes, Alice and Bob are joining us")
    elif response_alice == "Yes":
        say("We will meet in the lobby in 5 minutes, Alice is joining us")
    elif response_bob == "Yes":
        say("We will meet in the lobby in 5 minutes, Bob is joining us")
    else:
        say("No one is up for lunch")
```
errors: `[]`  
failed checks: `['meet_in_lobby_constraint person alice', 'meet_in_lobby_constraint person bob', 'say_constraint person alice', 'say_constraint person bob']`

### Qwen3-VL 8B Instruct — LunchTime (paraphrase 2, sample 1)

> Visit Jill's office and ask her if she would like to go for lunch tomorrow. If yes, ask her when (offer some reasonable lunch time options). Let me know what she said.

```python
def task_program(): 
    go_to("Jill's office")
    response = ask("Jill", "Would you like to go for lunch tomorrow?", ["Yes", "No"])
    if response == "Yes":
        lunch_time = ask("Jill", "When would you like to go for lunch?", ["12:00", "1:00", "2:00"])
        say("Jill said she would like to go for lunch at " + lunch_time)
    else:
        say("Jill said she does not want to go for lunch tomorrow")
```
errors: `[]`  
failed checks: `['say_constraint']`

### Gemma-3 12B — MailDelivery (paraphrase 3, sample 0)

> Find a mail bin in the mail room and carry it with you. Collect mail from every office by asking if there is any mail they'd like delivered. If yes, ask them to put it in the bin. Return the bin to the mail room and say which offices sent mail.

```python
def task_program():
    start_loc = get_current_location()
    go_to("mail room")
    pick("mail bin")
    list_of_rooms = get_all_rooms()
    offices_with_mail = []
    for room in list_of_rooms:
        if "office" not in room:
            continue
        go_to(room)
        response = ask("", "Do you have any mail to deliver?", ["Yes", "No"])
        if response == "Yes":
            say("Please put the mail in the bin")
            offices_with_mail.append(room)
        go_to("mail room")
    go_to(start_loc)
    if len(offices_with_mail) > 0:
        message = ""
        for office in offices_with_mail:
            message += office + ", "
        message += "sent mail"
        say(message)
    else:
        say("no offices sent mail")
    place("mail bin")
```
errors: `[]`  
failed checks: `['mail_room_after_visiting_all', 'place_at_mail_room', 'say_constraint person alice', 'say_constraint person bob', 'say_constraint person charlie']`

## timeout (non-terminating loop)

### Qwen2.5-Coder 1.5B — WeatherPoll (paraphrase 1, sample 2)

> Go to the main entrance. When someone shows up, ask them if they feel that it's hot out. Do this until you collect ten people's responses. Come back and tell me which percent of people think it's hot out.

```python
def task_program(): 
    start_loc = get_current_location()
    num_people = 0
    while num_people < 10:
        go_to("main entrance")
        if is_in_room("person"):
            response = ask("", "Is it hot out?", ["Yes", "No"])
            if response == "Yes":
                num_people += 1
    go_to(start_loc)
    percent_hot_out = (num_people / 10) * 100
    say(f"{percent_hot_out}% of people think it's hot out")
```
errors: `['SIM: TimeoutError: program should not timeout']`  
failed checks: `['ask_10_times', 'say_constraint percentage  6', 'say_constraint percentage 60|.*sixty|.*6']`

### Llama-3.2 3B — HalloweenList (paraphrase 1, sample 4)

> Go to every office, and if there is a person there, ask them if they'd like a chocolate, caramel, or gummy. Come back and tell me how many of each we need to buy.

```python
def task_program():    
    start_loc = get_current_location()
    list_of_rooms = get_all_rooms()
    num_chocolates = 0
    num_caramels = 0
    num_gummies = 0
    for room in list_of_rooms:
        if "office" not in room:
            continue
        go_to(room)
        person = is_in_room("person")
        while person:
            response = ask("", "Would you like a chocolate, caramel or gummy?", ["chocolate", "caramel", "gummy"])
            if response == "chocolate":
                num_chocolates += 1
            elif response == "caramel":
                num_caramels += 1
            elif response == "gummy":
                num_gummies += 1
            person = is_in_room("person")
    go_to(start_loc)
    say(f"We need to buy {num_chocolates} chocolates, {num_caramels} caramels and {num_gummies} gummies")
```
errors: `['SIM: TimeoutError: program should not timeout']`  
failed checks: `[]`

### Mistral 7B Instruct v0.3 — WeatherPoll (paraphrase 1, sample 0)

> Go to the main entrance. When someone shows up, ask them if they feel that it's hot out. Do this until you collect ten people's responses. Come back and tell me which percent of people think it's hot out.

```python
def task_program():
    count = 0
    while count < 10:
        go_to("main entrance")
        if is_in_room("person"):
            response = ask("", "Do you feel that it's hot out?", ["Yes", "No"])
            if response == "Yes":
                count += 1
    go_to(start_loc)
    percent = (count / 10.0) * 100
    say("" + str(percent) + "% of people think it's hot out")
```
errors: `["SIM: NameError: name 'start_loc' is not defined", 'SIM: TimeoutError: program should not timeout']`  
failed checks: `[]`

### Qwen2.5-Coder 7B — GetDrink (paraphrase 3, sample 3)

> Go to the lobby and ask any person there if they want iced tea, lemonade or a bottle of water. Bring whatever they asked for back from the kitchen.

```python
def task_program(): 
    start_loc = get_current_location()
    go_to("lobby")
    while True:
        if is_in_room("person"):
            response = ask("", "Do you want iced tea, lemonade or a bottle of water?", ["Iced Tea", "Lemonade", "Bottle of Water"])
            go_to("kitchen")
            pick(response)
            go_to(start_loc)
            place(response)
        time.sleep(1)
```
errors: `['SIM: TimeoutError: program should not timeout']`  
failed checks: `[]`

## go_to unknown location

### Qwen2.5-Coder 1.5B — LunchBreak (paraphrase 1, sample 3)

> Ask Alice in her office if she is up for lunch, and if yes, tell her that we will meet in the lobby in 5 minutes. Do the same for Bob. Come back and tell me who all are joining for lunch.

```python
def task_program(): 
    go_to("Alice's office")
    response = ask("Alice", "Are you up for lunch?", ["Yes", "No"])
    if response == "Yes":
        go_to("lobby")
        say("We will meet in the lobby in 5 minutes")
    else:
        go_to("Bob's office")
        response = ask("Bob", "Are you up for lunch?", ["Yes", "No"])
        if response == "Yes":
            go_to("lobby")
            say("We will meet in the lobby in 5 minutes")
    go_to("lobby")
    people_joining_lunch = []
    while True:
        if is_in_room("person"):
            people_joining_lunch.append(get_current_location())
        time.sleep(1)
    go_to(start_loc)
    message = ""
    for person in people_joining_lunch:
        message += person + ", "
    say(message)
```
errors: `['SIM: Exception: RobotGoToError: update_robot_location failed']`  
failed checks: `[]`

### Llama-3.2 3B — LunchBreak (paraphrase 3, sample 1)

> Ask Alice and Bob if they are up for lunch. If they say yes, tell them that we will meet in the lobby in five minutes. Come back and tell me who all are joining for lunch.

```python
def task_program():    
    go_to("Alice's office")
    response = ask("Alice", "Are you up for lunch?", ["Yes", "No"])
    if response == "Yes":
        go_to("Bob's office")
        response = ask("Bob", "Are you up for lunch?", ["Yes", "No"])
        if response == "Yes":
            go_to("lobby")
            say("We will meet in the lobby in five minutes")
    else:
        go_to("Alice's office")
        say("Sorry, Alice is not coming to lunch")
    go_to("Bob's office")
    if response == "Yes":
        go_to("lobby")
        say("We will meet in the lobby in five minutes")
    else:
        go_to("Bob's office")
        say("Sorry, Bob is not coming to lunch")
```
errors: `['SIM: Exception: RobotGoToError: update_robot_location failed']`  
failed checks: `['ask_before_say person bob', 'bob_alice', 'goto_before_say person alice', 'meet_in_lobby_constraint person alice', 'meet_in_lobby_constraint person bob', 'say_constraint person alice', 'say_constraint person bob']`

### Mistral 7B Instruct v0.3 — MailDelivery (paraphrase 0, sample 0)

> Pick up a mail bin from the mail room. Go to every office and ask if they have any mail they'd like delivered. If so, ask them to put it in the mail bin. Finally, meet me in the mail room with all the mail. Place the mail bin back and tell me which offices they are from.

```python
def task_program():
    go_to("mail room")
    pick("mail bin")
    list_of_offices = []
    for office in ["Arjun's office", "Jill's study", "Aiden's office"]:
        go_to(office)
        if is_in_room("person"):
            response = ask("", "Do you have any mail to deliver?", ["Yes", "No"])
            if response == "Yes":
                pick("mail")
                list_of_offices.append(office)
    go_to("mail room")
    place("mail bin")
    say("I collected mail from: " + ", ".join(list_of_offices))
```
errors: `['SIM: Exception: RobotGoToError: update_robot_location failed']`  
failed checks: `[]`

### Qwen2.5-Coder 7B — WeatherPoll (paraphrase 2, sample 1)

> Go wait for someone at the main entrance. Ask them if they feel it is hot out, then wait for the next person and ask the same question. Do this until you have ten responses, then come back and report the percentage of people who think it is hot out.

```python
def task_program(): 
    go_to("main entrance")
    count = 0
    num_people = 0
    while True:
        if is_in_room("person"):
            response = ask("", "Do you feel it is hot outside?", ["Yes", "No"])
            if response == "Yes":
                count += 1
            num_people += 1
        time.sleep(1)
        if num_people >= 10:
            break
    go_to("Eve's office")
    say(str(count / num_people * 100) + "% of people think it is hot outside")
```
errors: `['SIM: Exception: RobotGoToError: update_robot_location failed']`  
failed checks: `[]`

### Qwen3-VL 8B Instruct — LunchTime (paraphrase 3, sample 2)

> Ask Jill in her office whether she will be free to go for lunch tomorrow. If yes, offer her some reasonable time options to choose from, and come back and tell me what she said.

```python
def task_program(): 
    go_to("Jill's office")
    response = ask("Jill", "Will you be free to go for lunch tomorrow?", ["Yes", "No"])
    if response == "Yes":
        time_options = ask("Jill", "What time would you like to go?", ["12:00", "1:00", "2:00"])
        go_to("my office")
        say("Jill said she will go at " + time_options)
    else:
        go_to("my office")
        say("Jill said she is not free to go for lunch tomorrow")
```
errors: `['SIM: Exception: RobotGoToError: update_robot_location failed']`  
failed checks: `[]`

## ask() with nobody there / bad options

### Qwen2.5-Coder 1.5B — HalloweenList (paraphrase 4, sample 1)

> Go to every office with a person, and ask them if they would like a chocolate, caramel, or gummy, then come back and tell me how many of each people asked for.

```python
def task_program(): 
    start_loc = get_current_location()
    list_of_rooms = get_all_rooms()
    num_chocolate = 0
    num_caramel = 0
    num_gummy = 0
    for room in list_of_rooms:
        if "office" not in room:
            continue
        go_to(room)
        response = ask("", "Would you like a chocolate, caramel, or gummy?", ["Chocolate", "Caramel", "Gummy"])
        if response == "Chocolate":
            num_chocolate += 1
        elif response == "Caramel":
            num_caramel += 1
        elif response == "Gummy":
            num_gummy += 1
    go_to(start_loc)
    say("There are " + str(num_chocolate) + " chocolate, " + str(num_caramel) + " caramel, and " + str(num_gummy) + " gummy")
```
errors: `['SIM: Exception: RobotAskError: ask_agent failed']`  
failed checks: `['check_person_in_office']`

### Llama-3.2 3B — HalloweenList (paraphrase 4, sample 3)

> Go to every office with a person, and ask them if they would like a chocolate, caramel, or gummy, then come back and tell me how many of each people asked for.

```python
def task_program():    
    start_loc = get_current_location()
    list_of_rooms = get_all_rooms()
    count_dict = {"chocolate": 0, "caramel": 0, "gummy": 0}
    for room in list_of_rooms:
        if "office" not in room:
            continue
        go_to(room)
        response = ask("person", "Would you like a chocolate, caramel, or gummy?", ["chocolate", "caramel", "gummy"])
        count_dict[response] += 1
    go_to(start_loc)
    message = ""
    for key in count_dict:
        message += str(count_dict[key]) + " people asked for " + key + ", "
    message = message[:-2]
    say(message)
```
errors: `['SIM: Exception: RobotAskError: ask_agent failed']`  
failed checks: `['check_person_in_office']`

### Mistral 7B Instruct v0.3 — SetTemperature (paraphrase 3, sample 0)

> Go to Arjun's office and ask him if he would like his office to be warmer or colder. The thermostat says the temperature in the office is currently 72 degrees. Come back and tell me what temperature I should reset it to based on Arjun's preferences.

```python
def task_program():
    go_to("Arjun's office")
    current_temp = ask("", "What is the current temperature in your office?", ["72"])
    response = ask("Arjun", "Would you like your office to be warmer or colder?", ["warmer", "colder"])
    if response == "warmer":
        new_temp = int(current_temp) + 5
    else:
        new_temp = int(current_temp) - 5
    go_to("office")
    say("I should reset the temperature in Arjun's office to " + str(new_temp))
```
errors: `['SIM: Exception: RobotAskError: ask_agent failed']`  
failed checks: `[]`

### Qwen2.5-Coder 7B — LunchTime (paraphrase 3, sample 3)

> Ask Jill in her office whether she will be free to go for lunch tomorrow. If yes, offer her some reasonable time options to choose from, and come back and tell me what she said.

```python
def task_program(): 
    go_to("Jill's office") 
    response = ask("Jill", "Are you free to go for lunch tomorrow?", ["12:00 PM", "1:00 PM", "2:00 PM"]) 
    go_to(start_loc) 
    say("Jill said: " + response)
```
errors: `['SIM: Exception: RobotAskError: ask_agent failed']`  
failed checks: `[]`

### Qwen3-VL 8B Instruct — HalloweenList (paraphrase 2, sample 2)

> Check with every occupied office to see if the occupant would like a chocolate, caramel, or gummy. Let me know how many of each we need to buy.

```python
def task_program():    
    start_loc = get_current_location()
    list_of_rooms = get_all_rooms()
    chocolate_count = 0
    caramel_count = 0
    gummy_count = 0
    for room in list_of_rooms:
        if "office" not in room:
            continue
        go_to(room)
        response = ask("", "Would you like a chocolate, caramel, or gummy?", ["chocolate", "caramel", "gummy"])
        if response == "chocolate":
            chocolate_count += 1
        elif response == "caramel":
            caramel_count += 1
        else:
            gummy_count += 1
    go_to(start_loc)
    say("We need " + str(chocolate_count) + " chocolate(s), " + str(caramel_count) + " caramel(s), and " + str(gummy_count) + " gummy(s)")
```
errors: `['SIM: Exception: RobotAskError: ask_agent failed']`  
failed checks: `['check_person_in_office']`

### Gemma-3 12B — LunchBreak (paraphrase 2, sample 2)

> Go to Alice's and Bob's offices and ask each of them if they are up for lunch. If they say yes, tell them that we will meet in the lobby in 5 minutes. Come back and tell me who all are joining for lunch.

```python
def task_program():
    start_loc = get_current_location()
    alice_response = ask("Alice", "Are you up for lunch?", ["Yes", "No"])
    bob_response = ask("Bob", "Are you up for lunch?", ["Yes", "No"])
    joining_for_lunch = []
    if alice_response == "Yes":
        joining_for_lunch.append("Alice")
    if bob_response == "Yes":
        joining_for_lunch.append("Bob")
    go_to(start_loc)
    if len(joining_for_lunch) > 0:
        message = ""
        for person in joining_for_lunch:
            message += person + ", "
        message += "are joining for lunch"
        say(message)
    else:
        say("No one is joining for lunch")
```
errors: `['SIM: Exception: RobotAskError: ask_agent failed']`  
failed checks: `[]`

## pick() error (object absent / hands full)

### Qwen2.5-Coder 1.5B — HalloweenShopping (paraphrase 1, sample 3)

> For each office, check if there is anyone there. If there is, ask the person to choose how many (0-4) of each of the following they'd like: caramel, chocolate, or gummy. Come back and tell me how many of each we need to buy.

```python
def task_program(): 
    start_loc = get_current_location()
    list_of_rooms = get_all_rooms()
    for room in list_of_rooms:
        if "office" not in room:
            continue
        go_to(room)
        if is_in_room("person"):
            response = ask("", "How many of each do you want?", ["0", "1", "2", "3", "4"])
            if response == "0":
                continue
            elif response == "1":
                pick("caramel")
                pick("chocolate")
                pick("gummy")
            elif response == "2":
                pick("caramel")
                pick("chocolate")
                pick("gummy")
                pick("caramel")
                pick("chocolate")
                pick("gummy")
            elif response == "3":
                pick("caramel")
                pick("chocolate")
                pick("gummy")
                pick("caramel")
                pick("chocolate")
                pick("gummy")
                pick("caramel")
                pick("chocolate")
                pick("gummy")
            elif response == "4":
                pick("caramel")
                pick("chocolate")
                pick("gummy")
                pick("caramel")
                pick("chocolate")
                pick("gummy")
                pick("caramel")
                pick("chocolate")
                pick("gummy")
                pick("caramel")
                pick("chocolate")
                pick("gummy")
        go_to(start_loc)
    say("task is completed")
```
errors: `['SIM: Exception: RobotPickError: removeObject failed']`  
failed checks: `['say_at_start']`

### Llama-3.2 3B — HalloweenList (paraphrase 1, sample 2)

> Go to every office, and if there is a person there, ask them if they'd like a chocolate, caramel, or gummy. Come back and tell me how many of each we need to buy.

```python
def task_program():    
    start_loc = get_current_location()
    list_of_rooms = get_all_rooms()
    for room in list_of_rooms:
        if "office" not in room:
            continue
        go_to(room)
        response = ask("", "Would you like a chocolate, caramel, or gummy?", ["chocolate", "caramel", "gummy"])
        if is_in_room("person"):
            if response == "chocolate":
                pick("chocolate")
            elif response == "caramel":
                pick("caramel")
            elif response == "gummy":
                pick("gummy")
    go_to(start_loc)
    message = ""
    for item in ["chocolate", "caramel", "gummy"]:
        if is_in_room(item):
            message += item + ", "
    if len(message) > 0:
        message = message[:-1]
        say("I need to buy " + message)
    else:
        say("No one needs any of those things")
```
errors: `['SIM: Exception: RobotPickError: removeObject failed']`  
failed checks: `[]`

### Mistral 7B Instruct v0.3 — GetDrink (paraphrase 1, sample 2)

> Ask any visitor in the lobby if they would like a bottle of water, iced tea, or lemonade. Bring what they ask for from the kitchen.

```python
def task_program():
    go_to("lobby")
    while True:
        if is_in_room("visitor"):
            response = ask("", "Would you like a bottle of water, iced tea, or lemonade?", ["water", "iced tea", "lemonade"])
            go_to("kitchen")
            if response == "water":
                pick("bottle of water")
            elif response == "iced tea":
                pick("bottle of iced tea")
            else:
                pick("bottle of lemonade")
            go_to("lobby")
            say("Here is your drink.")
        time.sleep(1)
```
errors: `['SIM: Exception: RobotPickError: Robot is already holding bottle of iced tea', 'SIM: Exception: RobotPickError: Robot is already holding bottle of lemonade', 'SIM: Exception: RobotPickError: Robot is already holding bottle of water']`  
failed checks: `[]`

### Qwen2.5-Coder 7B — MailDelivery (paraphrase 1, sample 4)

> Go to the mail room to pick a mail bin. Ask at every office if they have any mail to deliver. If they reply yes, ask them to put the mail in the bin. Return to the mail room with the mail. Tell me at the mail room which offices these mail are from and put the mail bin back.

```python
def task_program(): 
    go_to("mail room")
    pick("mail bin")
    list_of_offices = get_all_rooms()
    for office in list_of_offices:
        if "office" not in office:
            continue
        go_to(office)
        response = ask("", "Do you have any mail to deliver?", ["Yes", "No"])
        if response == "Yes":
            pick("mail")
            go_to("mail room")
            place("mail")
    go_to("mail room")
    say("Mail from: ")
    for office in list_of_offices:
        if "office" not in office:
            continue
        go_to(office)
        if is_in_room("mail"):
            say(office + ", ")
    place("mail bin")
```
errors: `['SIM: Exception: RobotPickError: Robot is already holding mail bin']`  
failed checks: `['place_at_mail_room', 'say_constraint person alice', 'say_constraint person bob', 'say_constraint person charlie']`

### Qwen3-VL 8B Instruct — MailDelivery (paraphrase 1, sample 2)

> Go to the mail room to pick a mail bin. Ask at every office if they have any mail to deliver. If they reply yes, ask them to put the mail in the bin. Return to the mail room with the mail. Tell me at the mail room which offices these mail are from and put the mail bin back.

```python
def task_program(): 
    start_loc = get_current_location()
    go_to("mail room")
    pick("mail bin")
    list_of_offices = get_all_rooms()
    for office in list_of_offices:
        if "office" not in office:
            continue
        go_to(office)
        response = ask("", "Do you have any mail to deliver?", ["Yes", "No"])
        if response == "Yes":
            go_to("mail room")
            pick("mail")
            go_to(office)
            place("mail")
    go_to(start_loc)
    say("Mail is from: " + list_of_offices)
    go_to("mail room")
    place("mail bin")
```
errors: `['SIM: Exception: RobotPickError: Robot is already holding mail bin', 'SIM: TypeError: can only concatenate str (not "list") to str']`  
failed checks: `[]`

## place() error (not holding object)

### Qwen2.5-Coder 1.5B — FindBackpack (paraphrase 0, sample 2)

> Check where I left my backpack in all of the conference rooms and bring it back to me.

```python
def task_program(): 
    start_loc = get_current_location()
    list_of_rooms = get_all_rooms()
    backpack_location = None
    for room in list_of_rooms:
        if "conference room" not in room:
            continue
        go_to(room)
        if is_in_room("backpack"):
            backpack_location = room
            break
    go_to(start_loc)
    if backpack_location is not None:
        go_to(backpack_location)
        place("backpack")
    else:
        say("I could not find my backpack")
```
errors: `['SIM: Exception: RobotPlaceError: Robot is not holding backpack']`  
failed checks: `[]`

### Llama-3.2 3B — StaplerDelivery (paraphrase 0, sample 4)

> Check every printer room for a stapler, and deliver a stapler from the supply room to every printer room without a stapler.

```python
def task_program():    
    start_loc = get_current_location()
    list_of_rooms = get_all_rooms()
    printer_rooms_without_stapler = []
    for room in list_of_rooms:
        if "printer" not in room:
            continue
        go_to(room)
        if not is_in_room("stapler"):
            printer_rooms_without_stapler.append(room)
    go_to("supply room")
    pick("stapler")
    for room in printer_rooms_without_stapler:
        go_to(room)
        place("stapler")
    go_to(start_loc)
```
errors: `['SIM: Exception: RobotPlaceError: Robot is not holding stapler']`  
failed checks: `[]`

### Mistral 7B Instruct v0.3 — MailDelivery (paraphrase 1, sample 3)

> Go to the mail room to pick a mail bin. Ask at every office if they have any mail to deliver. If they reply yes, ask them to put the mail in the bin. Return to the mail room with the mail. Tell me at the mail room which offices these mail are from and put the mail bin back.

```python
def task_program():
    go_to("mail room")
    pick("mail bin")
    list_of_offices = []
    for office in ["Arjun's office", "Aiden's office", "Eve's office"]:
        if not is_in_room(office):
            continue
        response = ask(office, "Do you have any mail to deliver?", ["Yes", "No"])
        if response == "Yes":
            go_to(office)
            pick("mail")
            list_of_offices.append(office)
    say("These mails are from: " + ", ".join(list_of_offices))
    go_to("mail room")
    place("mail bin")
    place("mail")
```
errors: `['SIM: Exception: RobotPlaceError: Robot is not holding mail']`  
failed checks: `[]`

### Qwen2.5-Coder 7B — FindBackpack (paraphrase 3, sample 1)

> Go through every conference room and find my backpack, then bring it back to me.

```python
def task_program(): 
    start_loc = get_current_location()
    list_of_rooms = get_all_rooms()
    for room in list_of_rooms:
        if "conference room" not in room:
            continue
        go_to(room)
        if is_in_room("backpack"):
            go_to(start_loc)
            place("backpack")
            return
    say("I could not find my backpack") # should never reach here
```
errors: `['SIM: Exception: RobotPlaceError: Robot is not holding backpack']`  
failed checks: `[]`

### Qwen3-VL 8B Instruct — MailDelivery (paraphrase 3, sample 0)

> Find a mail bin in the mail room and carry it with you. Collect mail from every office by asking if there is any mail they'd like delivered. If yes, ask them to put it in the bin. Return the bin to the mail room and say which offices sent mail.

```python
def task_program(): 
    start_loc = get_current_location()
    go_to("mail room")
    pick("mail bin")
    list_of_rooms = get_all_rooms()
    offices_with_mail = []
    for room in list_of_rooms:
        if "office" not in room:
            continue
        go_to(room)
        response = ask("", "Is there any mail you'd like delivered?", ["Yes", "No"])
        if response == "Yes":
            offices_with_mail.append(room)
            go_to("mail room")
            place("mail bin")
    go_to(start_loc)
    message = "The following offices sent mail: "
    for office in offices_with_mail:
        message += office + ", "
    message += "and the mail has been collected."
    say(message)
```
errors: `['SIM: Exception: RobotPlaceError: Robot is not holding mail bin']`  
failed checks: `['mail_room_after_visiting_all', 'place_at_mail_room', 'say_constraint person alice', 'say_constraint person bob', 'say_constraint person charlie']`

### Gemma-3 12B — StaplerDelivery (paraphrase 4, sample 2)

> Check if every printer room has a stapler. If not, put a stapler from the supply room to every printer room without a stapler.

```python
def task_program():
    start_loc = get_current_location()
    list_of_rooms = get_all_rooms()
    printer_rooms_without_stapler = []
    for room in list_of_rooms:
        if "printer room" not in room:
            continue
        if not is_in_room("stapler"):
            printer_rooms_without_stapler.append(room)
    if len(printer_rooms_without_stapler) > 0:
        go_to("supply room")
        for _ in range(len(printer_rooms_without_stapler)):
            pick("stapler")
            for room in printer_rooms_without_stapler:
                go_to(room)
                place("stapler")
                printer_rooms_without_stapler.remove(room)
    go_to(start_loc)
    say("task is completed")
```
errors: `['SIM: Exception: RobotPlaceError: Robot is not holding stapler']`  
failed checks: `[]`

## NameError (undefined function/variable)

### Qwen2.5-Coder 1.5B — SayGoodDay (paraphrase 1, sample 2)

> Visit each lab and if someone is present, greet them with a pleasant Good Day!

```python
def task_program(): 
    start_loc = get_current_location()
    list_of_labs = get_all_rooms()
    for lab in list_of_labs:
        if "lab" not in lab:
            continue
        go_to(lab)
        if is_in_room("person"):
            greet_person("Good Day!")
        go_to(start_loc)
```
errors: `["SIM: NameError: name 'greet_person' is not defined"]`  
failed checks: `[]`

### Llama-3.2 3B — LunchTime (paraphrase 4, sample 2)

> Ask Jill in her office if she want to go for lunch tomorrow. If yes, give her some reasonable time options and ask her to choose a time. Finally come back and tell me what she said.

```python
def task_program(): 
    go_to("Jill's office")
    response = ask("Jill", "Do you want to go for lunch tomorrow?", ["Yes", "No"])
    if response == "Yes":
        options = ["11:00 AM", "12:30 PM", "1:15 PM"]
        response = ask("Jill", "What time do you want to go for lunch tomorrow?", options)
        go_to(start_loc)
        say("Jill said: " + response)
```
errors: `["SIM: NameError: name 'start_loc' is not defined"]`  
failed checks: `['say_constraint']`

### Mistral 7B Instruct v0.3 — MovieMessenger (paraphrase 3, sample 1)

> Go to Sally's office and ask her if she wants to go to the cinema with Mark. Tell Mark what Sally said, and if yes, ask Mark whether he wants to leave at 4PM, 5PM, or 6PM, and then go back to Sally's office and tell her what Mark said.

```python
def task_program():
    go_to("Sally's office")
    response = ask("Sally", "Do you want to go to the cinema with Mark?", ["Yes", "No"])
    if response == "Yes":
        go_to("Mark's office")
        response = ask("Mark", "What time do you want to leave?", ["4PM", "5PM", "6PM"])
        go_to("Sally's office")
        say("Mark said he wants to leave at " + response)
    else:
        go_to(start_loc)
        say("Sally does not want to go to the cinema with Mark")
```
errors: `["SIM: NameError: name 'start_loc' is not defined"]`  
failed checks: `['sally_decision', 'say_before_ask']`

### Qwen2.5-Coder 7B — SetTemperature (paraphrase 0, sample 0)

> The thermostat is set to 72 degrees. Go to Arjun's office and ask him if he'd like it to be warmer or colder. Come back and tell me what temperature I should set it to.

```python
def task_program(): 
    go_to("Arjun's office")
    response = ask("Arjun", "Should the thermostat be warmer or colder?", ["warmer", "colder"])
    if response == "warmer":
        new_temp = 74
    else:
        new_temp = 70
    go_to(start_loc)
    say("I should set the temperature to " + str(new_temp))
```
errors: `["SIM: NameError: name 'start_loc' is not defined"]`  
failed checks: `[]`

### Qwen3-VL 8B Instruct — WeatherPoll (paraphrase 2, sample 0)

> Go wait for someone at the main entrance. Ask them if they feel it is hot out, then wait for the next person and ask the same question. Do this until you have ten responses, then come back and report the percentage of people who think it is hot out.

```python
def task_program(): 
    count_hot = 0
    count_total = 0
    go_to("main entrance")
    while count_total < 10:
        if is_in_room("person"):
            response = ask("", "Do you feel it is hot out?", ["Yes", "No"])
            if response == "Yes":
                count_hot += 1
            count_total += 1
            go_to("main entrance")
    percentage = count_hot / count_total * 100
    go_to(start_loc)
    say("Percentage of people who think it is hot out: " + str(percentage) + "%")
```
errors: `["SIM: NameError: name 'start_loc' is not defined"]`  
failed checks: `[]`

### Gemma-3 12B — GrilledCheese (paraphrase 4, sample 2)

> Put together a list of grilled cheese ingredients. Head to Zarko's office and inquire about his available ingredients. Return and inform me of what he is missing.

```python
def task_program():
    grilled_cheese_ingredients = ["bread", "cheese", "butter"]
    go_to("Zarko's office")
    missing_ingredients = ask("Zarko", "What ingredients do you need?", grilled_cheese_ingredients)
    go_to(start_loc)
    say("Zarko is missing: " + missing_ingredients)
```
errors: `["SIM: NameError: name 'start_loc' is not defined"]`  
failed checks: `[]`

## other Python runtime error

### Qwen2.5-Coder 1.5B — LunchTime (paraphrase 1, sample 2)

> Go to Jill's office and ask her whether she's free to go for lunch tomorrow. If yes, ask her when (give her some reasonable times), and come back and tell me what she said.

```python
def task_program(): 
    go_to("Jill's office")
    response = ask("Jill", "Are you free to go for lunch tomorrow?", ["Yes", "No"])
    if response == "Yes":
        time.sleep(1)
        start_loc = get_current_location()
        list_of_times = ["9:00 AM", "12:00 PM", "3:00 PM"]
        for time in list_of_times:
            go_to("Jill's office")
            response = ask("", "When would you like to go for lunch tomorrow?", [time])
            if response == time:
                break
        go_to(start_loc)
        say("Jill said: " + response)
```
errors: `["SIM: UnboundLocalError: cannot access local variable 'time' where it is not associated with a value"]`  
failed checks: `['say_constraint']`

### Llama-3.2 3B — HalloweenShopping (paraphrase 1, sample 4)

> For each office, check if there is anyone there. If there is, ask the person to choose how many (0-4) of each of the following they'd like: caramel, chocolate, or gummy. Come back and tell me how many of each we need to buy.

```python
def task_program():    
    start_loc = get_current_location()
    list_of_rooms = get_all_rooms()
    for room in list_of_rooms:
        if "office" not in room:
            continue
        go_to(room)
        person = is_in_room("person")
        if person:
            num_caramel = ask("", "How many caramel candies would you like?", ["0", "1", "2", "3", "4"])
            num_chocolate = ask("", "How many chocolate candies would you like?", ["0", "1", "2", "3", "4"])
            num_gummy = ask("", "How many gummy candies would you like?", ["0", "1", "2", "3", "4"])
    go_to(start_loc)
    say("We need to buy: caramel=" + str(num_caramel) + ", chocolate=" + str(num_chocolate) + ", gummy=" + str(num_gummy))
```
errors: `["SIM: UnboundLocalError: cannot access local variable 'num_caramel' where it is not associated with a value"]`  
failed checks: `['say_at_start']`

### Mistral 7B Instruct v0.3 — LunchBreak (paraphrase 3, sample 4)

> Ask Alice and Bob if they are up for lunch. If they say yes, tell them that we will meet in the lobby in five minutes. Come back and tell me who all are joining for lunch.

```python
def task_program():
    go_to("Alice's office")
    response = ask("Alice", "Are you up for lunch?", ["Yes", "No"])
    if response == "Yes":
        people_joining_lunch += "Alice"
    go_to("Bob's office")
    response = ask("Bob", "Are you up for lunch?", ["Yes", "No"])
    if response == "Yes":
        people_joining_lunch += ", Bob"
    go_to("lobby")
    say("We will meet in the lobby in five minutes.")
    return people_joining_lunch
```
errors: `['SIM: Exception: RobotGoToError: update_robot_location failed', "SIM: UnboundLocalError: cannot access local variable 'people_joining_lunch' where it is not associated with a value"]`  
failed checks: `[]`

### Qwen2.5-Coder 7B — HalloweenShopping (paraphrase 0, sample 4)

> Go to every office, and if there is anyone there, ask them how many from 0 to 4 of the following treats they'd like: chocolate, caramel, and gummy. Come back and tell me how many of each we need to buy.

```python
def task_program(): 
    start_loc = get_current_location()
    list_of_rooms = get_all_rooms()
    num_chocolate = 0
    num_caramel = 0
    num_gummy = 0
    for room in list_of_rooms:
        if "office" not in room:
            continue
        go_to(room)
        if is_in_room("person"):
            response = ask("", "How many chocolate, caramel, and gummy would you like?", ["0", "1", "2", "3", "4"])
            num_chocolate += int(response[0])
            num_caramel += int(response[1])
            num_gummy += int(response[2])
    go_to(start_loc)
    say("We need to buy " + str(num_chocolate) + " chocolate, " + str(num_caramel) + " caramel, and " + str(num_gummy) + " gummy")
```
errors: `['SIM: IndexError: string index out of range']`  
failed checks: `[]`

### Qwen3-VL 8B Instruct — HalloweenShopping (paraphrase 1, sample 3)

> For each office, check if there is anyone there. If there is, ask the person to choose how many (0-4) of each of the following they'd like: caramel, chocolate, or gummy. Come back and tell me how many of each we need to buy.

```python
def task_program(): 
    start_loc = get_current_location()
    list_of_rooms = get_all_rooms()
    caramel_needed = 0
    chocolate_needed = 0
    gummy_needed = 0
    for room in list_of_rooms:
        if "office" not in room:
            continue
        go_to(room)
        if is_in_room("person"):
            response = ask("", "How many caramel, chocolate, or gummy would you like?", ["0", "1", "2", "3", "4"])
            caramel_needed += int(response[0])
            chocolate_needed += int(response[1])
            gummy_needed += int(response[2])
        go_to(start_loc)
    say("We need to buy " + str(caramel_needed) + " caramel, " + str(chocolate_needed) + " chocolate, and " + str(gummy_needed) + " gummy")
```
errors: `['SIM: IndexError: string index out of range']`  
failed checks: `['say_at_start']`

### Gemma-3 12B — WeatherPoll (paraphrase 0, sample 3)

> Go to the main entrance, and wait for someone to show up. Ask them if they feel it is hot out. Repeat this until you have 10 responses, and then come back and tell me what percent of people think it is hot out.

```python
def task_program():
    start_loc = get_current_location()
    go_to("main entrance")
    responses = []
    for _ in range(10):
        if is_in_room("person"):
            response = ask("", "Do you think it is hot out?", ["Yes", "No"])
            responses.append(response)
        time.sleep(1)
    hot_count = responses.count("Yes")
    percent_hot = (hot_count / len(responses)) * 100
    go_to(start_loc)
    say(f"{percent_hot}% of people think it is hot out")
```
errors: `['SIM: ZeroDivisionError: division by zero']`  
failed checks: `[]`

## syntax error

### Qwen2.5-Coder 1.5B — HalloweenShopping (paraphrase 0, sample 2)

> Go to every office, and if there is anyone there, ask them how many from 0 to 4 of the following treats they'd like: chocolate, caramel, and gummy. Come back and tell me how many of each we need to buy.

```python
def task_program(): 
    start_loc = get_current_location()
    list_of_rooms = get_all_rooms()
    treat_counts = [0, 0, 0]
    for room in list_of_rooms:
        if "office" not in room:
            continue
        go_to(room)
        if is_in_room("person"):
            response = ask("", "How many of each treat do you want?", ["0", "1", "2", "3", "4"])
            treat_counts[int(response)] += 1
    go_to(start_loc)
    message = ""
    for i in range(3):
        message += str(treat_counts[i]) + " treat(s) of treat" + (i+1) + "
"
    say(message)
```
errors: `['SIM: SyntaxError: unterminated string literal (detected at line 23)']`  
failed checks: `[]`

### Llama-3.2 3B — LunchBreak (paraphrase 0, sample 0)

> Ask if Alice and Bob in their offices are up for lunch. If yes, tell them that we'll meet in the lobby in 5 minutes. Come back and tell me who all are joining for lunch.

```python
def task_program():    
    go_to("Alice's office")
    response = ask("Alice", "Are you up for lunch?", ["Yes", "No"])
    if response == "Yes":
        go_to("Bob's office")
        bob_response = ask("Bob", "Are you up for lunch?", ["Yes", "No"])
        if bob_response == "Yes":
            go_to("lobby")
            say("We'll meet in 5 minutes")
            return
    else:
        go_to("Alice's office")
        response = ask("Alice", "Are you up for lunch?", ["Yes", "No"])
        if response == "Yes":
            go_to("Bob's office")
            bob_response = ask("Bob", "Are you up for lunch?", ["Yes", "No"])
            if bob_response == "Yes":
                go_to("lobby")
                say("We'll meet in 5 minutes")
                return
    go_to("Alice's office")
    response = ask("Alice", "Are you up for lunch?", ["Yes", "No"])
    if response == "Yes":
        go_to("Bob's office")
        bob_response = ask("Bob", "Are you up for lunch?", ["Yes", "No"])
        if bob_response == "Yes":
            go_to("lobby")
            say("We'll meet in 5 minutes")
            return
    else:
        go_to("Alice's office")
        response = ask("Alice", "Are you up for lunch?", ["Yes", "No"])
        if response == "Yes":
            go_to("Bob's office")
            bob_response = ask("Bob", "Are you up for lunch?", ["Yes", "No"])
            if bob_response == "Yes":
                go_to("lobby")
                say("We'll meet in 5 minutes")
                return
    go_to("Alice's office")
    response = ask("Alice", "Are you up for lunch?", ["Yes", "No"])
    if response == "Yes":
        go_to("Bob's office")
        bob_response = ask("Bob", "Are you up for lunch?", ["Yes", "No"])
        if bob_response == "Yes":
            go_to("lobby")
            say("We'll meet in 5 minutes")
            return
    else:
        go_to("Alice's office")
        response = ask("Alice", "Are you up for lunch?", ["Yes", "No"])
        if response == "Yes":
            go_to("Bob's office
```
errors: `['SIM: SyntaxError: unterminated string literal (detected at line 61)']`  
failed checks: `[]`

### Mistral 7B Instruct v0.3 — MailDelivery (paraphrase 3, sample 0)

> Find a mail bin in the mail room and carry it with you. Collect mail from every office by asking if there is any mail they'd like delivered. If yes, ask them to put it in the bin. Return the bin to the mail room and say which offices sent mail.

```python
def task_program():
    go_to("mail room")
    pick("mail bin")
    list_of_offices = ["Arjun's office", "Jill's study", "Aiden's office"]
    for office in list_of_offices:
        go_to(office)
        response = ask(office, "Do you have any mail to be delivered?", ["Yes", "No"])
        if response == "Yes":
            pick("mail")
            go_to("mail bin")
            place("mail")
    go_to("mail room")
    message = ""
    for office in list_of_offices:
        if is_in_room(office):
            message += office + " sent mail
"
    say(message)
```
errors: `['SIM: SyntaxError: unterminated string literal (detected at line 24)']`  
failed checks: `[]`
