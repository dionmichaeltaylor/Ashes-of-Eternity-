extends SceneTree
func _initialize()->void:
	var args:=OS.get_cmdline_user_args()
	if args.size()<2:quit(2);return
	var out:=args[0];DirAccess.make_dir_recursive_absolute(out);var rows:Array=[]
	for i in range(1,args.size()):
		var p:=args[i];var b:=FileAccess.get_file_as_bytes(p)
		if b.size()<52 or b.slice(0,4).get_string_from_ascii()!="GST2" or b.decode_u32(4)!=1 or b.decode_u32(36)!=0:quit(3);return
		var w:=b.decode_u16(40);var h:=b.decode_u16(42);var mips:=b.decode_u32(44);var fmt:=b.decode_u32(48)
		var im:=Image.create_from_data(w,h,mips>0,fmt,b.slice(52))
		if not im or im.is_empty() or im.get_data_size()!=b.size()-52:quit(4);return
		var before:=im.get_data_size()
		if im.decompress()!=OK or im.is_compressed():quit(5);return
		var label:=p.get_file().get_slice(".webp-",0)+".png"
		if im.save_png(out.path_join(label))!=OK:quit(6);return
		rows.append({"name":label,"file":p.get_file(),"format_id":fmt,"width":w,"height":h,"encoded_mip_levels":mips+1,"decoded_mip_levels":im.get_mipmap_count()+1,"actual_payload_bytes":before})
	var f:=FileAccess.open(out.path_join("receipt.json"),FileAccess.WRITE);f.store_string(JSON.stringify(rows,"  "));f.close();print("Actual CTEX decode ",rows.size());quit(0)
